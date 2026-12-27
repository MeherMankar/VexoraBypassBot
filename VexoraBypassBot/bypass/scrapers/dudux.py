"""
ddl.dudux.lol scraper — DUDU DDL index site.

The site is a Next.js SPA; download links are obtained entirely via its REST API
without needing to parse any HTML.

API endpoints (confirmed Dec 2026):
  GET  /api/posts?q=<title>&limit=<n>  — search; returns {items:[...], nextCursor}
  GET  /api/posts/<publicId>            — single-post detail; includes files[]
  POST /api/downloads                  — returns {url: "<signed-cdn-url>"}
       body: {"fileId": "<cuid>", "mirror": "r2" | "photos"}

Mirror types:
  "r2"     — Cloudflare R2 signed URL (direct .mkv/.mp4; supports range requests)
  "photos" — Google CDN (video-downloads.googleusercontent.com; auth-gated, may not stream)

Flow for a known page URL (https://ddl.dudux.lol/<slug>):
  1. Extract publicId from slug via /api/posts?q=<clean-slug-title>&limit=10
     OR by trying /api/posts/<numeric-id-from-slug> if the slug starts with an id.
  2. GET /api/posts/<publicId> → files[]
  3. POST /api/downloads for each file, prefer r2 over photos.

Flow for search (called by search_dudux in site_search.py):
  1. GET /api/posts?q=<title>&limit=20 → items[]
  2. For each matching item, POST /api/downloads for each file.
"""
from __future__ import annotations
import asyncio
import re
from urllib.parse import quote_plus, urlparse

from .._ddl_runtime import (
    DDLException,
    NetworkError,
    _SHORT_TIMEOUT,
    http,
)

_BASE = "https://ddl.dudux.lol"
_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
)
_HEADERS = {
    "User-Agent": _UA,
    "Accept": "application/json",
    "Origin": _BASE,
}

# Mirror preference order — r2 is a direct streamable CDN; photos is auth-gated
_MIRRORS = ["r2", "photos"]

# Minimum Jaccard title overlap to accept a search hit
_MIN_SCORE = 0.5


def _normalise_title(raw: str) -> str:
    """Strip quality/codec/source tags from a release title for comparison."""
    t = re.sub(
        r"\b(?:2160p|4k|1080p|720p|480p|hdr|bluray|webrip|web[-.]dl|dvdrip|hdcam|"
        r"amzn|nf|netflix|amazon|hulu|disney|zee5|sony|apple|hbo|multi|dual|hindi|"
        r"english|dubbed|sub|season|complete|pack|s\d{1,2}e\d{1,2}|"
        r"h\.?265|h\.?264|hevc|avc|dts|ddp?\d?|aac|ac3|eac3|dudu)\b.*",
        "",
        raw,
        flags=re.IGNORECASE,
    )
    t = re.sub(r"\.(mkv|mp4|avi|mov|wmv|flv|webm|ts)$", "", t, flags=re.IGNORECASE)
    return re.sub(r"[._-]+", " ", t).strip().lower()


def _title_score(query: str, candidate: str) -> float:
    """Jaccard similarity between word sets of normalised titles."""
    q = set(_normalise_title(query).split())
    c = set(_normalise_title(candidate).split())
    if not q or not c:
        return 0.0
    intersection = len(q & c)
    union = len(q | c)
    return intersection / union if union else 0.0


async def _get_download_url(file_id: str, page_url: str) -> tuple[str, str] | None:
    """
    Call POST /api/downloads for a file ID.
    Returns (url, mirror_label) for the first mirror that succeeds, or None.
    """
    for mirror in _MIRRORS:
        try:
            r = await http.post(
                f"{_BASE}/api/downloads",
                json={"fileId": file_id, "mirror": mirror},
                headers={
                    **_HEADERS,
                    "Content-Type": "application/json",
                    "Referer": page_url,
                },
                timeout=_SHORT_TIMEOUT,
            )
            if r.status_code == 200:
                text = r.text or ""
                url_m = re.search(r'"url"\s*:\s*"([^"]+)"', text)
                if url_m:
                    link = url_m.group(1).replace("\\/", "/")
                    if link.startswith("http"):
                        label = {"r2": "R2 Cloud", "photos": "Google CDN"}.get(mirror, mirror)
                        return link, label
        except Exception:
            pass
    return None


async def _get_post_detail(public_id: int) -> dict | None:
    """Fetch /api/posts/<publicId> and return the parsed JSON or None."""
    try:
        r = await http.get(
            f"{_BASE}/api/posts/{public_id}",
            headers=_HEADERS,
            timeout=_SHORT_TIMEOUT,
        )
        if r.status_code == 200:
            import json
            return json.loads(r.text)
    except Exception:
        pass
    return None


async def _resolve_post(public_id: int, page_url: str, release_title: str) -> str:
    """
    Fetch post detail, then resolve download URLs for all files.
    Returns formatted HTML output string.
    """
    post = await _get_post_detail(public_id)
    if not post:
        raise DDLException(f"dudux: could not fetch post detail for id={public_id}")

    files = post.get("files") or []
    if not files:
        raise DDLException(f"dudux: post id={public_id} has no files")

    display_title = (
        post.get("title")
        or release_title
        or f"DUDU Release #{public_id}"
    )

    # Resolve download URLs in parallel
    tasks = [_get_download_url(str(f["id"]), page_url) for f in files if f.get("id")]
    results = await asyncio.gather(*tasks)

    links: list[tuple[str, str, str]] = []  # (label, download_name, url)
    for f, result in zip(files, results):
        if result is None:
            continue
        url, mirror_label = result
        file_label = str(f.get("label") or mirror_label or "Download")
        download_name = str(f.get("downloadName") or "")
        links.append((f"{file_label} — {mirror_label}", download_name, url))

    if not links:
        raise DDLException(f"dudux: no download links obtained for post id={public_id}")

    out = [f"<b>🎬 {display_title[:120]}</b>", "", "<b>Download Links</b>"]
    for label, download_name, link_url in links:
        line = f'\n<b>{label}</b>'
        if download_name:
            line += f'\n<code>{download_name[:100]}</code>'
        line += f'\n<a href="{link_url}">Download</a>'
        out.append(line)

    return "\n".join(out)


async def _search_and_resolve(title: str, year: str = "") -> str:
    """
    Search dudux by title, pick the best match, resolve download URLs.
    Used when the input URL is `https://ddl.dudux.lol/<slug>` without a known publicId.
    """
    params = f"q={quote_plus(title)}&limit=20"
    if year:
        params += f"&year={year}"

    try:
        r = await http.get(
            f"{_BASE}/api/posts?{params}",
            headers=_HEADERS,
            timeout=_SHORT_TIMEOUT,
        )
        if r.status_code != 200:
            raise DDLException(f"dudux: search returned HTTP {r.status_code}")
        import json
        data = json.loads(r.text)
    except DDLException:
        raise
    except Exception as e:
        raise DDLException(f"dudux: search failed: {e}") from e

    items = data.get("items") or []
    if not items:
        raise DDLException(f"dudux: no results for '{title}'")

    # Year filter with ±1 tolerance
    def _year_ok(item: dict) -> bool:
        if not year:
            return True
        item_year = (item.get("releaseDate") or "")[:4]
        try:
            return abs(int(item_year) - int(year)) <= 1
        except ValueError:
            return True

    # Pick best matching item
    scored = [
        (item, _title_score(title, item.get("title", "")))
        for item in items
        if _year_ok(item)
    ]
    scored.sort(key=lambda x: x[1], reverse=True)

    if not scored or scored[0][1] < _MIN_SCORE:
        raise DDLException(
            f"dudux: no confident title match for '{title}' "
            f"(best score: {scored[0][1]:.2f})" if scored else f"dudux: no results for '{title}'"
        )

    best_item = scored[0][0]
    public_id = best_item.get("publicId")
    if not public_id:
        raise DDLException("dudux: search result has no publicId")

    page_url = f"{_BASE}/{best_item.get('slug', '')}"
    return await _resolve_post(int(public_id), page_url, str(best_item.get("title", "")))


async def dudux(url: str) -> str:
    """
    Main entry point. Accepts:
      https://ddl.dudux.lol/<slug>         — page URL from search results
      https://ddl.dudux.lol/id/<slug>      — legacy /id/ prefix (redirected to slug)

    Strategy:
      1. Try to extract publicId from the URL path (some slugs contain the numeric id).
      2. If not found, derive a search title from the slug and call /api/posts?q=...
    """
    parsed = urlparse(url)
    path = parsed.path.strip("/")

    # Strip /id/ prefix if present
    if path.startswith("id/"):
        path = path[3:]

    # Derive a human-readable title from the slug for the search query
    # Slugs are like: "the-dark-knight-2008-1080p-bluray" or "jawan-2023-hindi"
    slug_title = re.sub(r"[-_]+", " ", path)
    # Strip year and everything after the first quality tag
    slug_title = re.sub(
        r"\b(?:2160p|4k|1080p|720p|480p|19\d{2}|20\d{2}|hdr|bluray|webrip|web[-. ]dl|dvdrip|"
        r"hdcam|amzn|nf|netflix|amazon|hulu|h265|h264|hevc|dudu)\b.*",
        "",
        slug_title,
        flags=re.IGNORECASE,
    ).strip()
    year_m = re.search(r"\b(19\d{2}|20\d{2})\b", path)
    year = year_m.group(1) if year_m else ""

    if not slug_title:
        raise DDLException(f"dudux: could not derive title from URL: {url}")

    return await _search_and_resolve(slug_title, year)
