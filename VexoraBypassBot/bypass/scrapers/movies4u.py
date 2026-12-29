"""Scrape Movies4u posts while preserving the quality/language link groups."""
from __future__ import annotations

from html import escape
from re import search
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


async def movies4u(url: str) -> str:
    try:
        response = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"Movies4u: {type(e).__name__}") from e

    if response.status_code != 200:
        raise DDLException(f"Movies4u: page returned HTTP {response.status_code}")

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Movies4u"
    content = (
        soup.select_one(".entry-content")
        or soup.select_one("article")
        or soup.select_one("main")
        or soup
    )

    groups: dict[str, list[str]] = {}
    current_group = ""
    in_download_section = False
    seen: set[str] = set()
    page_host = (urlparse(url).hostname or "").lower()

    for element in content.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "a"]):
        if element.name != "a":
            heading = element.get_text(" ", strip=True)
            if not in_download_section:
                if search(r"\bdownload\s+links?\b", heading, flags=2):
                    in_download_section = True
                continue
            if heading and not search(r"\bdownload\s+links?\b", heading, flags=2):
                current_group = heading
            continue

        if not in_download_section or not current_group:
            continue

        label = element.get_text(" ", strip=True)
        if not label:
            label = str(element.get("aria-label") or element.get("title") or "")
        if not label:
            image_labels = []
            for image in element.find_all("img", alt=True):
                image_alt = image.get("alt")
                if isinstance(image_alt, str):
                    image_labels.append(image_alt)
            label = " ".join(image_labels)
        if not label or not search(r"\b(download|batch|zip)\b", label, flags=2):
            continue

        href_value = element.get("href")
        if not isinstance(href_value, str):
            continue
        href = href_value.strip()
        if not href:
            continue
        href = urljoin(url, href)
        parsed = urlparse(href)
        host = (parsed.hostname or "").lower()
        if parsed.scheme.lower() not in {"http", "https"} or not host:
            continue
        if host == page_host or "movies4u" in host.split(".") or href in seen:
            continue

        seen.add(href)
        groups.setdefault(current_group, []).append(
            f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'
        )

    if not groups:
        raise DDLException("Movies4u: no quality/language download links found")

    lines = [f"<b>🎬 {escape(title)}</b>"]
    for group, links in groups.items():
        lines.extend(["", f"<b>{escape(group)}</b>"])
        lines.extend(links)
    return "\n".join(lines)


async def movies4u_links(url: str) -> str:
    """
    Collect m4ulinks.xyz download links from a movies4u.garden post.
    These links point to pages with hubcloud/gdflix direct download buttons.
    """
    try:
        response = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"Movies4u: {type(e).__name__}") from e

    if response.status_code != 200:
        raise DDLException(f"Movies4u: HTTP {response.status_code}")

    soup = BeautifulSoup(response.text, "html.parser")
    title_tag = soup.title
    title = title_tag.get_text(" ", strip=True).split(" - Movies4u")[0].strip() if title_tag else "Movies4u"

    from html import escape as _escape
    links: list[str] = []
    seen: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = str(a.get("href", "")).strip()
        label = a.get_text(strip=True) or "Download"
        if href.startswith("http") and href not in seen and _is_ddl_link(href):
            seen.add(href)
            links.append(f'<a href="{_escape(href, quote=True)}">{_escape(label)}</a>')

    if not links:
        raise DDLException("Movies4u: no download links found on page")

    lines = [f"<b>🎬 {_escape(title[:120])}</b>", "", "<b>Download Links</b>"]
    lines.extend(links)
    return "\n".join(lines)
