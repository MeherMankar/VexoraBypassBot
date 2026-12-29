"""Provider resolver extracted from the legacy module."""
from __future__ import annotations

from html import escape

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


async def sharespark(url: str) -> str:
    """
    Scrape ShareSpark article pages for DDL download links grouped by quality headings.
    No secondary network requests — all links are collected directly from the page.
    """
    try:
        res = await cf.get("?action=printpage;".join(url.split("?")))
    except NetworkError as e:
        raise DDLException(f"ShareSpark: {type(e).__name__}") from e

    soup = BeautifulSoup(res.text, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "ShareSpark"

    content = (
        soup.select_one("article")
        or soup.select_one("div.entry-content")
        or soup.select_one("main")
        or soup
    )

    sections: dict[str, list[str]] = {}
    current_heading = "Download Links"
    seen: set[str] = set()

    for el in content.find_all(["h2", "h3", "h4", "strong", "a"]):
        tag = el.name
        if tag in ("h2", "h3", "h4"):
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
            if _is_ddl_link(href):
                seen.add(href)
                label = el.get_text(" ", strip=True) or "Download"
                sections.setdefault(current_heading, []).append(
                    f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'
                )

    if not sections:
        raise DDLException("ShareSpark: no download links found on page")

    lines = [f"<b>🎬 {escape(title)}</b>"]
    for section, links in sections.items():
        lines.extend(["", f"<b>{escape(section)}</b>"])
        lines.extend(links)
    return "\n".join(lines)
