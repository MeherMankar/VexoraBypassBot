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


async def vegamoviez(url: str) -> str:
    """
    Scrape VegaMovieZ (vegamoviez.cv) post pages for DDL links.

    Post structure:
      <h5> quality/language/size label
      <p><a href="https://nexdrive.beer/..."><button>Download Now</button></a></p>

    Each DDL link is passed through checker.py to get the final direct download URL.
    """
    try:
        resp = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"VegaMovieZ: {type(e).__name__}") from e

    if resp.status_code != 200:
        raise DDLException(f"VegaMovieZ: HTTP {resp.status_code}")

    soup = BeautifulSoup(resp.text, "html.parser")
    post_title = soup.title.get_text(" ", strip=True) if soup.title else "VegaMovieZ"

    sections: dict[str, list[str]] = {}
    current_heading = "Download Links"
    content = (
        soup.select_one("article")
        or soup.select_one("div.entry-content")
        or soup
    )

    for el in content.find_all(["h1", "h5", "a"]):
        tag = el.name
        if tag in ("h1", "h5"):
            text = el.get_text(strip=True)
            if text:
                current_heading = text
        elif tag == "a":
            href = el.get("href", "")
            if not href.startswith("http"):
                continue
            if _is_ddl_link(href):
                label = el.get_text(strip=True) or "Download"
                sections.setdefault(current_heading, []).append(
                    f'<a href="{href}">{label}</a>'
                )

    if not sections:
        raise DDLException("VegaMovieZ: no download links found on page")

    out = f"<b>\U0001f3ac {post_title}</b>\n"
    for heading, links in sections.items():
        out += f"\n<b>{heading}</b>\n"
        out += " | ".join(links) + "\n"
    return out
