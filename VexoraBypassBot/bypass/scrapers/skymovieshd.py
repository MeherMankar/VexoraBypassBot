"""Provider resolver extracted from the legacy module."""
from __future__ import annotations

from html import escape
from asyncio import gather
from urllib.parse import urljoin

from .._scrape_runtime import (
    BeautifulSoup,
    DDLException,
    NetworkError,
    cf,
    urlparse,
)

_DDL_HOST_LABELS = {
    "linkshub", "hblinks", "katlinks", "sharespark", "multicloudlinks",
    "hubcloud", "gdflix", "nexdrive", "filebee", "filepress",
    "hubdrive", "katdrive", "drivefire", "drivehub", "uploadhub",
    "gdtot", "appurl", "extralink", "buzzheavier", "vikingfile",
    "pixeldrain", "fuckingfast", "filesdl",
}
_DIRECT_CDN_PATTERNS = ("r2.cloudflarestorage.com", "workers.dev", "cdn.pixeldrain.")

def _host_label(hostname: str) -> str:
    parts = (hostname or "").lower().removeprefix("www.").split(".")
    return parts[-2] if len(parts) >= 2 else hostname.lower()

def _is_ddl_link(href: str) -> bool:
    try:
        from urllib.parse import urlparse as _up
        host = (_up(href).hostname or "").lower()
        if any(p in host for p in _DIRECT_CDN_PATTERNS):
            return True
        return _host_label(host) in _DDL_HOST_LABELS
    except Exception:
        return False


async def skymovieshd(url: str) -> str:
    """
    Scrape SkyMoviesHD pages for DDL download links grouped by quality headings.
    Uses only the initial page fetch — no secondary network requests.
    """
    try:
        r = await cf.get(url, allow_redirects=False)
    except NetworkError as e:
        raise DDLException(f"SkyMoviesHD: {type(e).__name__}") from e

    soup = BeautifulSoup(r.text, "html.parser")

    path = (urlparse(url).path or "/").rstrip("/")
    is_index = path in ("", "/")
    if not is_index:
        is_index = path.startswith(("/category/", "/tag/", "/page/", "/search"))

    if is_index:
        post_urls: list[tuple[str, str]] = []
        seen_posts: set[str] = set()
        for anchor in soup.find_all("a", href=True):
            href = urljoin(url, str(anchor.get("href", "")).strip())
            parsed = urlparse(href)
            if parsed.scheme not in ("http", "https"):
                continue
            if parsed.hostname != urlparse(url).hostname:
                continue
            post_path = parsed.path.rstrip("/")
            if not post_path.startswith("/movie/") or not post_path.endswith(".html"):
                continue
            if href in seen_posts:
                continue
            seen_posts.add(href)
            title = anchor.get_text(" ", strip=True) or post_path.rsplit("/", 1)[-1]
            post_urls.append((href, title))

        if not post_urls:
            raise DDLException("SkyMoviesHD: no movie posts found on index page")

        async def _scrape_post(post_url: str, post_title: str) -> str:
            try:
                return await skymovieshd(post_url)
            except DDLException as exc:
                return f"<b>{escape(post_title[:60])}</b>\n<i>Error: {escape(str(exc))}</i>"
            except Exception as exc:
                return f"<b>{escape(post_title[:60])}</b>\n<i>Error: {escape(type(exc).__name__)}</i>"

        capped = post_urls[:20]
        results = await gather(
            *[_scrape_post(post_url, title) for post_url, title in capped]
        )
        header = (
            f"<b>SkyMoviesHD - {escape(urlparse(url).hostname or 'Index')}</b>\n"
            f"<i>Showing {len(capped)} of {len(post_urls)} movie posts</i>"
        )
        return header + "\n\n━━━━━━━━━━━━━━━━━━━━\n\n".join(results)

    # Extract title from known element
    t = soup.select('div[class^="Robiul"]')
    title_text = t[-1].get_text(" ", strip=True).replace("Download ", "") if t else ""

    content = (
        soup.select_one("article")
        or soup.select_one("div.entry-content")
        or soup
    )

    sections: dict[str, list[str]] = {}
    current_heading = "Download Links"
    seen: set[str] = set()

    for el in content.find_all(["h3", "h4", "strong", "a"]):
        tag = el.name
        if tag in ("h3", "h4"):
            text = el.get_text(" ", strip=True)
            if text:
                current_heading = text
        elif tag == "strong":
            text = el.get_text(" ", strip=True)
            if text and any(
                q in text.upper()
                for q in ("480P", "720P", "1080P", "2160P", "4K", "DOWNLOAD")
            ):
                current_heading = text
        elif tag == "a":
            href = el.get("href", "").strip()
            if not href.startswith("http") or href in seen:
                continue
            host = (urlparse(href).hostname or "").lower()
            if _is_ddl_link(href) or "howblogs" in host:
                seen.add(href)
                label = el.get_text(" ", strip=True) or "Download"
                sections.setdefault(current_heading, []).append(
                    f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'
                )

    if not sections:
        raise DDLException("SkyMoviesHD: no download links found on page")

    lines = []
    if title_text:
        lines.append(f"<i>{escape(title_text)}</i>")
    for section, links in sections.items():
        lines.extend(["", f"<b>{escape(section)}</b>"])
        lines.extend(f"• {link}" for link in links)
    return "\n".join(lines)
