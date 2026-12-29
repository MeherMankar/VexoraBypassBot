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


async def filmyfly(url: str) -> str:
    """
    Scrape FilmyFly/FilmyFiy pages through their Linkmake download pages.

    FilmyFly-family posts expose one Linkmake URL. Linkmake then lists the
    quality/size-labelled DDL mirrors for the title.
    Falls back to scanning the filmyfly page directly if no linkmake URL is found.
    """
    try:
        response = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"FilmyFly: {type(e).__name__}") from e

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "FilmyFly"
    linkmake_url = next(
        (
            anchor["href"].strip()
            for anchor in soup.find_all("a", href=True)
            if (urlparse(anchor["href"]).hostname or "").lower().removeprefix("www.")
            == "linkmake.in"
            and "/view/" in anchor["href"]
        ),
        None,
    )

    links: list[tuple[str, str]] = []
    seen: set[str] = set()

    if linkmake_url:
        try:
            linkmake_response = await cf.get(linkmake_url)
        except NetworkError as e:
            raise DDLException(f"FilmyFly: Linkmake unavailable ({type(e).__name__})") from e

        linkmake_soup = BeautifulSoup(linkmake_response.text, "html.parser")
        for anchor in linkmake_soup.find_all("a", href=True):
            href = anchor["href"].strip()
            if not href.startswith("http"):
                continue
            if _is_ddl_link(href) and href not in seen:
                seen.add(href)
                label = anchor.get_text(" ", strip=True) or "Download"
                links.append((label, href))

    # Fallback: if no linkmake URL found or no links collected, scan the filmyfly page directly
    if not links:
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()
            if not href.startswith("http"):
                continue
            if _is_ddl_link(href) and href not in seen:
                seen.add(href)
                label = anchor.get_text(" ", strip=True) or "Download"
                links.append((label, href))

    if not links:
        raise DDLException("FilmyFly: no download links found")

    lines = [f"<b>🎬 {title}</b>", "", "<b>Download Links</b>"]
    lines.extend(f'<a href="{href}">{label}</a>' for label, href in links)
    return "\n".join(lines)
