"""
Load environment variables from config.env (preferred) or .env into os.environ
so the bot's conf() helper can pick them up.

Do NOT hardcode credentials here. Edit config.env instead.

GIST_URL support
----------------
If the environment variable GIST_URL is set (or present in config.env / .env),
its value must be the raw URL of a secret GitHub Gist containing a config.env
file, e.g.:
  https://gist.githubusercontent.com/<user>/<gist-id>/raw/config.env

The Gist is fetched once at startup and its KEY=VALUE pairs are merged into
os.environ (existing env vars and anything already in config.env take
precedence, so local overrides always win).
"""
import os
import urllib.request
from pathlib import Path


def _load_env_file(*candidates):
    """Parse a simple KEY=VALUE env file, ignoring comments and blank lines.
    Opens in binary mode so CRLF line endings are handled correctly on all
    platforms (Windows, WSL, Linux).
    Returns the parsed dict (key -> value) without writing to os.environ.
    """
    for path in candidates:
        p = Path(path)
        if p.is_file():
            return _parse_env_text(p.read_bytes().decode("utf-8", errors="replace"))
    return {}


def _parse_env_text(text: str) -> dict:
    """Parse KEY=VALUE lines from a string. Ignores comments and blank lines."""
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            result[key] = value
    return result


def _fetch_gist(url: str) -> dict:
    """Fetch a raw Gist URL and parse it as a KEY=VALUE env file.
    Returns an empty dict on any error so a bad URL never crashes the bot.
    """
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "VexoraBypassBot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return _parse_env_text(resp.read().decode("utf-8", errors="replace"))
    except Exception as exc:
        print(f"[config] WARNING: could not fetch GIST_URL ({url!r}): {exc}")
        return {}


def _apply(pairs: dict):
    """Write key/value pairs into os.environ, skipping keys already set."""
    for key, value in pairs.items():
        if key not in os.environ:
            os.environ[key] = value


# ── 1. Load local config.env / .env first (highest priority) ─────────────────
local = _load_env_file("config.env", ".env")
_apply(local)

# ── 2. If GIST_URL is now known, fetch and merge the Gist ────────────────────
#   Keys already in os.environ (from step 1 or the real environment) win.
gist_url = os.environ.get("GIST_URL") or local.get("GIST_URL")
if gist_url:
    _apply(_fetch_gist(gist_url))
