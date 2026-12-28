"""
Provider resolver for extraflix — ExtraFlix (e15.extraflix.mobi and mirrors).

ExtraFlix posts contain quality-specific download buttons linking to various
DDL aggregator sites. The site has changed its link provider over time:

Confirmed patterns (may coexist on same page):
  links.linkshub.fun/view/...     — original Linkshub embed
  hblinks.lol/archives/...        — HBLinks archive pages
  katlinks.co/archives/...        — KatLinks archive pages  
  sharespark.to/view/...          — ShareSpark embed
  multicloudlinks.com/view/...    — MultiCloudLinks embed
  hubcloud.mov/...                — direct HubCloud
  gdflix.vip/file/...             — direct GDFlix
  nexdrive.fit/...                — direct NexDrive
  filebee.live/file/...           — direct FileBee

Strategy: collect ALL recognised download page URLs from the post page,
then resolve each one through the existing DDL handler (direct_link_checker).
If none of the known patterns are found, fall back to any external anchor
that is a known DDL site.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from .._scrape_runtime import (
    BeautifulSoup,
    DDLException,
    NetworkError,
    cf,
    urlparse,
)

# Host labels (second-to-last label) accepted as DDL mirror pages.
# These will be collected from the ExtraFlix post page and each resolved
# separately by the caller (direct_link_checker chain).
_DDL_PAGE_LABELS = {
    # Aggregator embed pages
    "linkshub", "hblinks", "katlinks", "sharespark", "multicloudlinks",
    # Direct DDL providers also embedded as buttons
    "hubcloud", "gdflix", "nexdrive", "filebee", "filepress",
    "hubdrive", "katdrive", "drivefire", "drivehub", "uploadhub",
    "gdflix", "gdtot", "appurl",
}

# Sub-paths that identify a valid download/embed page on aggregators
# (rule out homepage / category / search links on these hosts)
_DDL_PAGE_PATH_PREFIXES = {
    "linkshub": "/view/",
    "hblinks": "/archives/",
    "katlinks": "/archives/",
    "sharespark": "/view/",
    "multicloudlinks": "/view/",
}


def _host_label(hostname: str) -> str:
    """Return the second-to-last DNS label (e.g. 'linkshub' from 'links.linkshub.fun')."""
    labels = (hostname or "").lower().removeprefix("www.").replace(".", " ").split()
    # strip TLD and return second-to-last label
    parts = hostname.lower().replace(".", " ").split()
    if len(parts) >= 2:
        return parts[-2]
    return hostname.lower()


def _is_ddl_page(href: str) -> bool:
    """Return True if href looks like a DDL mirror / embed page we should follow."""
    try:
        u = urlparse(href)
        label = _host_label(u.hostname or "")
        if label not in _DDL_PAGE_LABELS:
            return False
        # For aggregators, require the expected path prefix to avoid collecting
        # homepages or unrelated links
        prefix = _DDL_PAGE_PATH_PREFIXES.get(label)
        if prefix and not u.path.startswith(prefix):
            return False
        return True
    except Exception:
        return False


async def extraflix(url: str) -> str:
    """
    Scrape an ExtraFlix movie post and collect all DDL mirror / embed page URLs,
    then resolve each one using the existing bypass chain.

    Returns formatted HTML with all resolved links grouped by mirror page.
    """
    try:
        response = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"ExtraFlix: {type(e).__name__}") from e

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "ExtraFlix"

    # ── Collect all DDL mirror/embed pages linked from this post ─────────────
    mirror_pages: list[str] = []
    seen_pages: set[str] = set()

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if href and _is_ddl_page(href) and href not in seen_pages:
            seen_pages.add(href)
            mirror_pages.append(href)

    # ── Fallback: collect any recognised DDL-label links if nothing found ────
    if not mirror_pages:
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()
            if not href.startswith("http"):
                continue
            try:
                label = _host_label(urlparse(href).hostname or "")
                if label in _DDL_PAGE_LABELS and href not in seen_pages:
                    seen_pages.add(href)
                    mirror_pages.append(href)
            except Exception:
                pass

    if not mirror_pages:
        raise DDLException("ExtraFlix: no DDL download pages found on this post")

    # ── Resolve each mirror page via the standard bypass chain ───────────────
    # Import here to avoid circular import at module level
    from VexoraBypassBot.bypass.checker import direct_link_checker

    links: list[tuple[str, str]] = []
    seen_links: set[str] = set()
    errors: list[str] = []

    for mirror_page in mirror_pages:
        try:
            result = await direct_link_checker(mirror_page)
        except DDLException as e:
            errors.append(f"{urlparse(mirror_page).hostname}: {e}")
            continue
        except Exception as e:
            errors.append(f"{urlparse(mirror_page).hostname}: {type(e).__name__}")
            continue

        # result may be a string, a list of strings, or formatted HTML
        if isinstance(result, str):
            # It's already formatted HTML output from a scraper
            # Extract all hrefs from it, or treat the whole thing as the link block
            href_matches = re.findall(r'href=["\']([^"\']+)["\']', result)
            if href_matches:
                for href in href_matches:
                    if href.startswith("http") and href not in seen_links:
                        seen_links.add(href)
                        label = anchor.get_text(" ", strip=True) if (anchor := None) else mirror_page
                        links.append((f"Mirror ({urlparse(mirror_page).hostname})", href))
            else:
                # The whole string is a formatted result — append as a block
                links.append((f"Mirror ({urlparse(mirror_page).hostname})", result))
        elif isinstance(result, list):
            for item in result:
                if isinstance(item, str) and item.startswith("http") and item not in seen_links:
                    seen_links.add(item)
                    links.append((f"Mirror ({urlparse(mirror_page).hostname})", item))

    if not links:
        err_detail = "; ".join(errors[:3]) if errors else "unknown reason"
        raise DDLException(f"ExtraFlix: mirror pages found but all failed ({err_detail})")

    out = [f"<b>🎬 {title}</b>", "", "<b>Download Links</b>"]
    for label, link_or_html in links:
        if link_or_html.startswith("<"):
            # Already formatted HTML block from inner scraper
            out.append(f"\n{link_or_html}")
        else:
            out.append(f'\n<b>{label}</b>\n<a href="{link_or_html}">Download</a>')

    return "\n".join(out)
