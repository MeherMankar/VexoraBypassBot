"""Provider resolver extracted from the legacy module."""
from __future__ import annotations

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


async def bollyflix(url: str) -> str:
    """
    Scrape Bollyflix movie/series pages for supported DDL mirror links.

    Bollyflix pages are WordPress-style index pages. Download buttons may be
    grouped below quality headings and commonly point to GDFlix, HubCloud,
    HubDrive, DriveHub, or related mirror hosts.
    """
    try:
        response = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"Bollyflix: {type(e).__name__}") from e

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Bollyflix"
    content = (
        soup.select_one("article")
        or soup.select_one("div.entry-content")
        or soup.select_one("main")
        or soup
    )

    sections: dict[str, list[str]] = {}
    heading = "Download Links"
    seen: set[str] = set()

    for element in content.find_all(["h2", "h3", "h4", "strong", "a"]):
        if element.name in {"h2", "h3", "h4"}:
            heading = element.get_text(" ", strip=True) or heading
            continue
        if element.name == "strong":
            text = element.get_text(" ", strip=True)
            if any(
                token in text.upper()
                for token in ("480P", "720P", "1080P", "2160P", "4K", "DOWNLOAD")
            ):
                heading = text
            continue

        href = element.get("href", "").strip()
        if not href.startswith(("http://", "https://")) or href in seen:
            continue
        if _is_ddl_link(href):
            seen.add(href)
            label = element.get_text(" ", strip=True) or "Download"
            sections.setdefault(heading, []).append(f'<a href="{href}">{label}</a>')

    if not sections:
        raise DDLException("Bollyflix: no supported download links found")

    lines = [f"<b>🎬 {title}</b>"]
    for section, links in sections.items():
        lines.extend(["", f"<b>{section}</b>", " | ".join(links)])
    return "\n".join(lines)
