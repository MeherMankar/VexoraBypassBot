"""
Site watcher — polls hdhub4u (or any site hdhub4u() can scrape) for new posts
and auto-bypasses them to a Telegram channel.

Storage: shares the configured SQLite or PostgreSQL database with api_keys.

Usage (bot commands, owner only):
    /watch add <site_url> <channel_id> [interval_minutes]
    /watch list
    /watch remove <site_url>
    /watch pause <site_url>
    /watch resume <site_url>

The poller runs as an asyncio background task started from __main__.main().
"""
from __future__ import annotations

import asyncio
import threading
import time
from contextlib import closing
from typing import Optional
from urllib.parse import urljoin, urlparse
from logging import getLogger

from VexoraBypassBot.core.storage import (
    connect_database,
    get_database_path,
    get_placeholder,
    uses_postgres,
)

LOGGER = getLogger(__name__)

_DB_PATH = None if uses_postgres() else get_database_path()
_PLACEHOLDER = get_placeholder()
_lock    = threading.Lock()


def _connect():
    return connect_database(_DB_PATH)


# ── Schema ─────────────────────────────────────────────────────────────────────

def _init_db() -> None:
    with _lock, closing(_connect()) as con:
        if uses_postgres():
            con.execute("""
                CREATE TABLE IF NOT EXISTS site_watchers (
                    id           BIGSERIAL PRIMARY KEY,
                    site_url     TEXT NOT NULL UNIQUE,
                    channel_id   BIGINT NOT NULL,
                    interval_min INTEGER NOT NULL DEFAULT 10,
                    active       INTEGER NOT NULL DEFAULT 1,
                    added_at     BIGINT NOT NULL,
                    last_checked BIGINT
                )
            """)
        else:
            con.execute("""
                CREATE TABLE IF NOT EXISTS site_watchers (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    site_url     TEXT NOT NULL UNIQUE,
                    channel_id   INTEGER NOT NULL,
                    interval_min INTEGER NOT NULL DEFAULT 10,
                    active       INTEGER NOT NULL DEFAULT 1,
                    added_at     INTEGER NOT NULL,
                    last_checked INTEGER
                )
            """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS seen_posts (
                post_url   TEXT PRIMARY KEY,
                watcher_id BIGINT NOT NULL,
                seen_at    BIGINT NOT NULL
            )
        """)
        con.commit()


_init_db()


# ── Watcher CRUD ───────────────────────────────────────────────────────────────

def add_watcher(site_url: str, channel_id: int, interval_min: int = 10) -> bool:
    """Add a new watcher. Returns False if already exists (updates instead)."""
    now = int(time.time())
    with _lock, closing(_connect()) as con:
        existing = con.execute(
            f"SELECT id FROM site_watchers WHERE site_url = {_PLACEHOLDER}",
            (site_url,),
        ).fetchone()
        if existing:
            con.execute(
                "UPDATE site_watchers SET channel_id="
                f"{_PLACEHOLDER}, interval_min={_PLACEHOLDER}, active=1 "
                f"WHERE site_url={_PLACEHOLDER}",
                (channel_id, interval_min, site_url),
            )
            con.commit()
            return False
        con.execute(
            "INSERT INTO site_watchers (site_url, channel_id, interval_min, added_at) "
            f"VALUES ({', '.join([_PLACEHOLDER] * 4)})",
            (site_url, channel_id, interval_min, now),
        )
        con.commit()
        return True


def remove_watcher(site_url: str) -> bool:
    with _lock, closing(_connect()) as con:
        cur = con.execute(
            f"DELETE FROM site_watchers WHERE site_url={_PLACEHOLDER}",
            (site_url,),
        )
        con.commit()
        return cur.rowcount > 0


def set_active(site_url: str, active: bool) -> bool:
    with _lock, closing(_connect()) as con:
        cur = con.execute(
            f"UPDATE site_watchers SET active={_PLACEHOLDER} "
            f"WHERE site_url={_PLACEHOLDER}",
            (1 if active else 0, site_url),
        )
        con.commit()
        return cur.rowcount > 0


def list_watchers() -> list[dict]:
    with _lock, closing(_connect()) as con:
        rows = con.execute(
            "SELECT * FROM site_watchers ORDER BY added_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def _mark_seen(watcher_id: int, post_url: str) -> None:
    with _lock, closing(_connect()) as con:
        con.execute(
            "INSERT INTO seen_posts (post_url, watcher_id, seen_at) "
            f"VALUES ({', '.join([_PLACEHOLDER] * 3)}) "
            "ON CONFLICT (post_url) DO NOTHING",
            (post_url, watcher_id, int(time.time())),
        )
        con.commit()


def _is_seen(post_url: str) -> bool:
    with _lock, closing(_connect()) as con:
        return con.execute(
            f"SELECT 1 FROM seen_posts WHERE post_url={_PLACEHOLDER}",
            (post_url,),
        ).fetchone() is not None


def _update_last_checked(watcher_id: int) -> None:
    with _lock, closing(_connect()) as con:
        con.execute(
            f"UPDATE site_watchers SET last_checked={_PLACEHOLDER} "
            f"WHERE id={_PLACEHOLDER}",
            (int(time.time()), watcher_id),
        )
        con.commit()


# ── Post link extractor (from index page HTML) ─────────────────────────────────

def _extract_post_urls(html: str, site_url: str) -> list[str]:
    """
    Extract individual post URLs from an hdhub4u index page.
    Returns a deduplicated list of absolute post URLs, newest first.
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    parsed = urlparse(site_url)
    site_host   = parsed.hostname or ""
    site_origin = f"{parsed.scheme}://{site_host}"

    skip_prefixes = (
        "/page/", "/category/", "/tag/", "/wp-", "/feed", "/author/",
        "/disclaimer", "/how-to", "/join-our", "/request-a", "/HDHub4u",
    )
    skip_exts = (".apk", ".zip", ".exe", ".png", ".jpg", ".ico")

    urls: list[str] = []
    seen: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = urljoin(site_url, a["href"].strip())
        if not href.startswith("http"):
            continue

        p = urlparse(href)
        if (p.hostname or "") != site_host:
            continue
        path = p.path.rstrip("/")
        if not path or path == "/":
            continue
        if any(path.startswith(x) for x in skip_prefixes):
            continue
        if any(path.endswith(x) for x in skip_exts):
            continue

        title = a.get_text(strip=True)
        if len(title) <= 10:   # nav links are short
            continue

        if href not in seen:
            seen.add(href)
            urls.append(href)

    return urls


# ── Link resolver ──────────────────────────────────────────────────────────────

async def _resolve_intermediate_links(result: str) -> str:
    """
    Recursively resolve URLs embedded in scraper output, including resolvers
    that return multiple mirror URLs such as HowBlogs.

    Links that fail to resolve are left unchanged.
    """
    import re
    from VexoraBypassBot.core.resolver_queue import resolve_link

    anchor_pattern = re.compile(
        r'(<a\b[^>]*\bhref=["\'])(https?://[^"\']+)(["\'][^>]*>.*?</a>)',
        re.IGNORECASE | re.DOTALL,
    )
    url_pattern = re.compile(r'https?://[^\s<>"\']+', re.IGNORECASE)
    max_depth = 3
    max_links = 20
    resolved_count = 0

    def embedded_urls(value: str) -> list[str]:
        anchors = list(anchor_pattern.finditer(value))
        urls = [match.group(2) for match in anchors]
        for match in url_pattern.finditer(value):
            if not any(anchor.start() <= match.start() < anchor.end() for anchor in anchors):
                urls.append(match.group(0).rstrip(".,;:!?)]}"))
        return list(dict.fromkeys(urls))

    async def resolve_terminal_urls(url: str, depth: int, seen: frozenset[str]) -> list[str]:
        nonlocal resolved_count
        if depth >= max_depth or url in seen or resolved_count >= max_links:
            return [url]
        seen = seen | {url}
        resolved_count += 1
        try:
            resolved = await resolve_link(url)
        except Exception as error:
            LOGGER.warning(f"[Watcher] nested bypass failed for {url}: {error}")
            return [url]

        candidates: list[str] = []
        if isinstance(resolved, str):
            value = resolved.strip()
            if value.startswith(("http://", "https://")):
                candidates = [value]
            else:
                candidates = embedded_urls(value)
        elif isinstance(resolved, list):
            for item in resolved:
                if not isinstance(item, str):
                    continue
                value = item.strip()
                if value.startswith(("http://", "https://")):
                    candidates.append(value)
                else:
                    candidates.extend(embedded_urls(value))

        if not candidates or candidates == [url]:
            return [url]

        terminals: list[str] = []
        for candidate in dict.fromkeys(candidates):
            terminals.extend(await resolve_terminal_urls(candidate, depth + 1, seen))
            if resolved_count >= max_links:
                break
        return list(dict.fromkeys(terminals)) or [url]

    anchors = list(anchor_pattern.finditer(result))
    hrefs = list(dict.fromkeys(match.group(2) for match in anchors))[:max_links]
    if not hrefs:
        return result

    replacements = await asyncio.gather(*[
        resolve_terminal_urls(href, 0, frozenset())
        for href in hrefs
    ])
    replacement_map = dict(zip(hrefs, replacements))

    output: list[str] = []
    cursor = 0
    for anchor in anchors:
        if anchor.group(2) not in replacement_map or anchor.start() < cursor:
            continue
        output.append(result[cursor:anchor.start()])
        terminal_urls = replacement_map[anchor.group(2)]
        if terminal_urls == [anchor.group(2)]:
            output.append(anchor.group(0))
        else:
            output.append("\n".join(
                f'<a href="{url}">'
                f'{"Download" if len(terminal_urls) == 1 else f"Mirror {index}"}'
                "</a>"
                for index, url in enumerate(terminal_urls, start=1)
            ))
        cursor = anchor.end()
    output.append(result[cursor:])
    return "".join(output)


# ── Core poll logic ────────────────────────────────────────────────────────────

async def _poll_watcher(watcher: dict, bot) -> None:
    """
    Check one watcher for new posts and send bypassed results to its channel.
    `bot` is the wzgram Client instance.
    """
    from VexoraBypassBot.core.networking import cf
    from VexoraBypassBot.bypass.scrape import hdhub4u, extraflix, vegamoviez, skymovieshd
    from VexoraBypassBot.core.exceptions import DDLException

    watcher_id = watcher["id"]
    site_url   = watcher["site_url"]
    channel_id = watcher["channel_id"]

    # Pick the right per-post scraper based on the watched site's hostname
    _host  = urlparse(site_url).hostname or ""
    _hlabels = _host.split(".")
    if "extraflix" in _hlabels:
        _scraper      = extraflix
        _site_label   = "ExtraFlix"
    elif "vegamoviez" in _hlabels:
        _scraper      = vegamoviez
        _site_label   = "VegaMovieZ"
    elif "skymovieshd" in _hlabels:
        _scraper      = skymovieshd
        _site_label   = "SkyMoviesHD"
    else:
        # Default: hdhub4u-compatible scraper
        _scraper      = hdhub4u
        _site_label   = "HDHub4u"

    # Fetch index page
    try:
        resp = await cf.get(site_url)
        if resp.status_code != 200:
            LOGGER.warning(f"[Watcher] {site_url} returned {resp.status_code}")
            return
    except Exception as e:
        LOGGER.warning(f"[Watcher] fetch failed for {site_url}: {e}")
        return

    post_urls = _extract_post_urls(resp.text, site_url)
    new_posts  = [u for u in post_urls if not _is_seen(u)]

    if not new_posts:
        LOGGER.debug(f"[Watcher] no new posts on {site_url}")
        _update_last_checked(watcher_id)
        return

    LOGGER.info(f"[Watcher] {len(new_posts)} new post(s) on {site_url}")

    for post_url in new_posts:
        try:
            result = await _scraper(post_url)
        except DDLException as e:
            LOGGER.warning(f"[Watcher] scrape failed for {post_url}: {e}")
            _mark_seen(watcher_id, post_url)   # mark seen anyway to avoid retry loops
            continue
        except Exception as e:
            LOGGER.warning(f"[Watcher] unexpected error for {post_url}: {e}")
            continue

        # Resolve intermediate links (greenmotors, nexdrive, etc.) to final CDN URLs
        result = await _resolve_intermediate_links(result)

        # Send to channel — split if over 4096 chars
        header = f"🆕 <b>New on {_site_label}</b>\n<a href=\"{post_url}\">Open post</a>\n\n"
        full   = header + result
        chunks = _split_message(full, 4096)
        for chunk in chunks:
            try:
                await bot.send_message(channel_id, chunk,
                                       disable_web_page_preview=True)
                await asyncio.sleep(1)   # stay under Telegram rate limit
            except Exception as e:
                LOGGER.warning(f"[Watcher] send failed to {channel_id}: {e}")
                break

        _mark_seen(watcher_id, post_url)
        await asyncio.sleep(2)   # small gap between posts

    _update_last_checked(watcher_id)


def _split_message(text: str, limit: int) -> list[str]:
    """Split a Telegram message on line boundaries without cutting HTML anchors."""
    if len(text) <= limit:
        return [text]

    parts: list[str] = []
    current = ""
    for line in text.replace("\r\n", "\n").split("\n"):
        separator = "\n" if current else ""
        if len(current) + len(separator) + len(line) > limit:
            if current:
                parts.append(current.rstrip())
                current = ""
            # A single link line is short enough to be retained as one unit.
            if len(line) <= limit:
                current = line
                continue
            if parts:
                parts[-1] = parts[-1].rstrip()
            parts.append(line)
            continue
        current += separator + line

    if current:
        parts.append(current.rstrip())
    return parts


# ── Background task ────────────────────────────────────────────────────────────

async def run_watcher_loop(bot) -> None:
    """
    Runs forever as an asyncio task.
    Checks each active watcher on its configured interval.
    """
    LOGGER.info("[Watcher] Background poller started")
    # Track next-due time per watcher id
    next_due: dict[int, float] = {}

    while True:
        await asyncio.sleep(60)   # wake up every minute, check what's due
        watchers = list_watchers()
        now = time.time()

        for w in watchers:
            if not w["active"]:
                continue
            wid      = w["id"]
            interval = w["interval_min"] * 60
            due      = next_due.get(wid, 0)
            if now < due:
                continue
            # Fire and forget — don't await so other watchers aren't blocked
            asyncio.create_task(_poll_watcher(w, bot))
            next_due[wid] = now + interval
