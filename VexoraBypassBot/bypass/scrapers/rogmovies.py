"""
Rogmovies scraper — rogmovies.hair

WordPress-based Indian movie site. Download buttons link directly to
nexdrive.beer/genxfm... pages which are already handled by nexdrive.py.

URL patterns:
  https://rogmovies.hair/<post-slug>/   — individual movie/series post
  https://rogmovies.hair/               — homepage (not useful for bypass)

Post structure:
  Each post has download buttons labelled:
    "⚡ G-Direct [Instant]"   → nexdrive.beer/genxfm.../
    "⚡ V-Cloud [Resumable]"  → nexdrive.beer/genxfm.../

We scrape all nexdrive.beer links and format them as HTML output.
direct_link_checker then resolves each nexdrive link to a CDN URL.
"""
from __future__ import annotations

from .._scrape_runtime import (
    BeautifulSoup,
    DDLException,
    NetworkError,
    cf,
    urlparse,
)

# Download link hosts found on rogmovies posts
_DOWNLOAD_HOSTS = (
    "nexdrive", "drivehub", "hubcloud", "gdflix", "vegadrive",
    "filebee", "filepress", "vcloud", "buzzheavier", "vikingfile",
)


async def rogmovies(url: str) -> str:
    """Scrape a rogmovies.hair post and return all download links."""
    try:
        resp = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"rogmovies: {type(e).__name__}") from e

    if resp.status_code != 200:
        raise DDLException(f"rogmovies: HTTP {resp.status_code}")

    html = resp.text or ""
    if "just a moment" in html.lower() and len(html) < 20000:
        raise DDLException("rogmovies: Cloudflare challenge not bypassed")

    soup = BeautifulSoup(html, "html.parser")

    # Extract title
    title_tag = soup.find("title")
    title = (
        title_tag.get_text(strip=True)
        .replace(" | Rogmovies Official", "")
        .replace("Rogmovies Official", "")
        .replace("Download ", "")
        .strip()
        if title_tag
        else "Rogmovies"
    )

    # Find all download links — look for nexdrive and other DDL hosts
    links: list[tuple[str, str]] = []
    seen: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = str(a.get("href", "")).strip()
        label = a.get_text(strip=True) or "Download"

        if not href.startswith("http") or href in seen:
            continue

        host = (urlparse(href).hostname or "").lower()
        if any(h in host for h in _DOWNLOAD_HOSTS):
            seen.add(href)
            # Clean up label
            clean_label = (
                label.replace("⚡", "").strip()
                or host.split(".")[0].title()
            )
            links.append((clean_label, href))

    if not links:
        raise DDLException(f"rogmovies: no download links found in post {url}")

    # Format as HTML output (scraper style)
    out = [f"<b>🎬 {title[:120]}</b>", "", "<b>Download Links</b>"]
    for label, href in links:
        out.append(f'\n<b>{label}</b>\n<a href="{href}">Download</a>')

    return "\n".join(out)
