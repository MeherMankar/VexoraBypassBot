"""
m4ulinks.xyz / ddl.dudux.lol scraper — Movies4u-style download link pages.

URL patterns:
  https://m4ulinks.xyz/number/<id>
  https://ddl.dudux.lol/<path>

The page lists direct download links from supported DDL sites:
  hubcloud.mov, gdflix.vip, and other supported hosts.

We scrape all external links and return them as HTML output.
Each link is then resolved by direct_link_checker().
"""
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


async def m4ulinks(url: str) -> str:
    """Scrape m4ulinks.xyz download page for DDL hub links."""
    try:
        resp = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"m4ulinks: {type(e).__name__}") from e

    if resp.status_code != 200:
        raise DDLException(f"m4ulinks: HTTP {resp.status_code}")

    html = resp.text or ""
    if "just a moment" in html.lower() and len(html) < 20000:
        raise DDLException("m4ulinks: Cloudflare challenge not bypassed")

    soup = BeautifulSoup(html, "html.parser")

    # Extract page title for output
    title = soup.find("title")
    page_title = title.get_text(strip=True).replace(" – Movies4u", "").strip() if title else "m4ulinks"

    # Self-link skip list — hosts that are part of the aggregator itself
    _SELF_HOSTS = (
        "m4ulinks", "movies4u", "dudux", "google.com", "facebook", "twitter",
        "whatsapp", "telegram.dog", "imdb", "rockybhai", "jquery",
        "fonts.g", "cloudflare", "tinyurl.com", "t.me",
    )

    links: list[tuple[str, str]] = []
    seen: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = str(a.get("href", "")).strip()
        if not href.startswith("http"):
            continue
        host = (urlparse(href).hostname or "").lower()
        if any(x in host for x in _SELF_HOSTS):
            continue
        if href in seen:
            continue
        if not _is_ddl_link(href):
            continue
        seen.add(href)
        label = a.get_text(strip=True) or host.split(".")[0].title()
        links.append((label, href))

    if not links:
        raise DDLException(f"m4ulinks: no download links found on page {url}")

    # Format as HTML output
    out = [f"<b>🎬 {page_title[:100]}</b>", "", "<b>Download Links</b>"]
    for label, link_url in links:
        out.append(f'\n<b>{label}</b>\n<a href="{link_url}">Download</a>')

    return "\n".join(out)
