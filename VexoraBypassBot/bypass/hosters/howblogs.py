"""Linkstaker link-protector bypass for howblogs.xyz.

howblogs.xyz/<id> returns an HTML page whose body text contains the real
DDL mirror URLs as plain text (no JS challenge, no captcha).  A simple
regex over the response text recovers them.
"""
from __future__ import annotations

import re

from .._ddl_runtime import (
    DDLException,
    NetworkError,
    cf,
    urlparse,
)

# Provider hostname labels that is_provider_url / _has_host_label recognise.
# Keep in sync with _DDL_HOST_LABELS in skymovieshd.py and checker.py.
_PROVIDER_LABELS = {
    "drivehub", "hubdrive", "hubcloud", "multicloudlinks",
    "drivenext", "gdflix", "nexdrive", "filebee", "filepress",
    "katdrive", "drivefire", "uploadhub", "gdtot", "appurl",
    "extralink", "buzzheavier", "vikingfile", "pixeldrain",
    "fuckingfast", "filesdl", "linkshub", "hblinks", "katlinks",
    "sharespark",
}


def _is_provider_href(url: str) -> bool:
    """Return True if url belongs to a known DDL provider."""
    try:
        host = (urlparse(url).hostname or "").lower().removeprefix("www.")
        # Match on second-level label (e.g. "hubcloud" from "new3.hubcloud.in")
        parts = host.split(".")
        label = parts[-2] if len(parts) >= 2 else host
        return label in _PROVIDER_LABELS
    except Exception:
        return False


async def howblogs(url: str) -> list[str]:
    """
    Fetch a howblogs.xyz link-protection page and return all DDL provider
    URLs found in the page body.

    Returns a list of resolved provider URLs (may be empty only if the page
    contains none, in which case DDLException is raised).
    """
    try:
        resp = await cf.get(url)
    except NetworkError as e:
        raise DDLException(f"HowBlogs: {type(e).__name__}") from e

    # Extract every https?:// URL from the raw page text
    candidates = re.findall(r"https?://[^\s\"'<>]+", resp.text)

    # Filter to known DDL provider hostnames only
    links = [u.rstrip(".,;)") for u in candidates if _is_provider_href(u)]

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for lnk in links:
        if lnk not in seen:
            seen.add(lnk)
            unique.append(lnk)

    if not unique:
        raise DDLException("HowBlogs: no provider links found on page")

    return unique
