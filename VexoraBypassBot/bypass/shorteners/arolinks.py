"""Provider resolver extracted from the legacy module."""
from __future__ import annotations

from .._ddl_runtime import (
    BeautifulSoup,
    DDLException,
    _extract_vplink_partner_url,
    _json,
    _to_thread,
)

async def arolinks(url: str) -> str:
    """
    arolinks.com — partner-chain bypass with the shortcode's wait window.

    Confirmed flow (Oct 2026, discovered via CDP spy):
      1. GET arolinks.com/<code>  → set refXXX + gt_uc_ + AppSession cookies
      2. GET the rotating partner landing → article 1
      3. GET article 1
      4. GET partner /readmore/ → next landing URL
      5. GET second landing → article 2
      6. GET article 2
      7. Wait for Arolinks' unlock window, then GET Arolinks again
      8. Return gt-link href or POST /links/go
    """
    import re as _re2
    import time as _time

    _UA = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
    )
    code = url.rstrip("/").split("/")[-1]

    def _run_sync() -> str:
        import requests as _req
        import time as _time

        # Use plain requests for the rotating partner chain.
        s = _req.Session()
        s.headers.update({"User-Agent": _UA})
        started_at = _time.monotonic()

        def _js_redirect(text: str) -> str | None:
            match = _re2.search(
                r"""(?:window|document)\.location(?:\.href)?\s*=\s*
                ["']((?:https?:)?(?:\\?/\\?/|//)[^"']+)["']""",
                text,
                _re2.IGNORECASE | _re2.VERBOSE,
            )
            if not match:
                return None
            return match.group(1).replace("\\/", "/")

        # Step 1: GET arolinks → set refXXX + gt_uc_ cookies
        r1 = s.get(url, timeout=15)
        if r1.status_code != 200:
            raise DDLException(f"arolinks: HTTP {r1.status_code}")

        partner = _extract_vplink_partner_url(r1.text, str(r1.url))
        if not partner:
            raise DDLException("arolinks: partner URL not found in page")

        from urllib.parse import urlparse as _urlparse
        partner_origin = (
            f"{_urlparse(partner).scheme}://{_urlparse(partner).netloc}"
        )

        # Step 2: partner landing 1 → article 1
        r2 = s.get(partner, headers={"Referer": url}, timeout=30)
        if r2.status_code >= 500:
            raise DDLException(f"arolinks: partner down (HTTP {r2.status_code})")
        art1 = _js_redirect(r2.text) or _extract_vplink_partner_url(r2.text, str(r2.url))
        if not art1:
            raise DDLException("arolinks: partner landing 1 redirect not found")
        s.get(art1, headers={"Referer": partner}, timeout=15)

        # Step 3: partner readmore → second landing
        r_rm = s.get(f"{partner_origin}/readmore/", headers={"Referer": art1}, timeout=15)
        tl2 = _js_redirect(r_rm.text) or \
              f"{partner_origin}/studyeducations/?educationsscholorships={code}&pgtr=10&st=2"

        # Step 4: partner landing 2 → article 2
        r3 = s.get(tl2, headers={"Referer": art1}, timeout=15)
        art2 = _js_redirect(r3.text) or art1
        s.get(art2, headers={"Referer": tl2}, timeout=15)

        # Arolinks serves its unlock form only after the shortener's wait window.
        _time.sleep(max(0, 110 - (_time.monotonic() - started_at)))

        # Step 5: retry Arolinks with the current partner article as Referer.
        rf = s.get(url, headers={"Referer": art2, "User-Agent": _UA}, timeout=30)
        if rf.status_code != 200:
            raise DDLException(f"arolinks: final page HTTP {rf.status_code}")

        soup_f = BeautifulSoup(rf.text, "html.parser")
        golink = soup_f.select_one("form#go-link")
        if not golink and not soup_f.find(
            "a", id="gt-link", href=lambda h: h and h.startswith("http")
        ):
            import cloudscraper as _cs
            sess = _cs.create_scraper(
                browser={"browser": "chrome", "platform": "windows", "mobile": False}
            )
            for cookie in s.cookies:
                if "arolinks" in (cookie.domain or ""):
                    sess.cookies.set(cookie.name, cookie.value, domain=cookie.domain)
            for name in ("refNqtedK", f"ref{code}", "gt_uc_", "AppSession"):
                val = s.cookies.get(name)
                if val:
                    sess.cookies.set(name, val, domain="arolinks.com")
            rf = sess.get(
                url,
                headers={"Referer": art2, "User-Agent": _UA},
                timeout=30,
            )
            if rf.status_code != 200:
                raise DDLException(f"arolinks: final page HTTP {rf.status_code}")
            soup_f = BeautifulSoup(rf.text, "html.parser")
        else:
            sess = s

        # Fast path: gt-link anchor already has destination
        gt_link = soup_f.find("a", id="gt-link",
                              href=lambda h: h and h.startswith("http"))
        if gt_link:
            return gt_link["href"]

        # Standard go-link form
        golink = soup_f.select_one("form#go-link")
        if not golink:
            raise DDLException(
                f"arolinks: go-link form not found on final page — "
                "partner session may not have been established"
            )
        hidden = {
            inp.get("name"): inp.get("value", "")
            for inp in golink.find_all("input")
            if inp.get("name")
        }
        action = golink.get("action") or "/links/go"
        if not action.startswith("http"):
            action = f"https://arolinks.com{action}"

        counter_m = _re2.search(r'"counter_value"\s*:\s*(\d+)', rf.text)
        counter = int(counter_m.group(1)) if counter_m else 0
        if counter > 0:
            _time.sleep(counter + 1)

        r_go = sess.post(
            action, data=hidden,
            headers={"Referer": str(rf.url), "X-Requested-With": "XMLHttpRequest"},
            timeout=20,
        )
        try:
            result = _json.loads(r_go.content)
        except Exception:
            raise DDLException(f"arolinks: non-JSON response — {r_go.text[:200]}")
        dest = result.get("url")
        if not dest:
            raise DDLException(f"arolinks: {result.get('message', 'no URL in response')}")
        return dest

    try:
        return await _to_thread(_run_sync)
    except DDLException:
        raise
    except Exception as exc:
        raise DDLException(f"arolinks: {type(exc).__name__} — {exc}") from exc
