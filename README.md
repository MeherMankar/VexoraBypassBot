<div align="center">
    <a href="https://github.com/MeherMankar">
        <kbd>
            VexoraBypassBot
        </kbd>
    </a>

## ***VexoraBypassBot***

<i>A **Fast, Async, Multi-Threaded Bypass Telegram Bot** for mass-bypassing shorteners and extracting direct download links.</i>

[**Demo Bot**](https://t.me/VexoraBypassBot) | [**Supported Sites**](#supported-sites) | [**Support**](https://t.me/meherpatil)

[**Contributor guide**](CONTRIBUTING.md) | [**Resolver flows**](RESOLVERS.md)

</div>

---

## ***Features***
- Fully async — built with `httpx`, `curl_cffi`, and `wreq` Chrome136 fingerprinting
- LoopBypass — recursively resolves nested shortener/DDL chains to terminal URLs
- Nested `/bypass` and `/search` resolution — follows scraper HTML, lists, bare URLs, and intermediate mirrors
- Simultaneous multi-link bypass
- `/search` — concurrent title search across supported index sites, then bypasses found movie pages
- `/watch` — polls a configured site homepage/index and sends new posts to a Telegram channel
- HTTP REST API — `/bypass`, `/bypass/batch`, `/search`, `/search-and-bypass`, `/status`
- Authorized Chats & Topics support
- Inline Bypass (use anywhere — enable via BotFather → Inline Mode)
- **Channel Auto-Bypass** — bot edits channel posts in-place, replacing links silently
- **PROXY_URL** — residential proxy rotation for sites that block datacenter IPs
- HubCloud aliases are detected automatically from the exact `hubcloud` hostname label and routed through the canonical endpoint when needed
- **PEAK_API_KEY** — pure-HTTP Turnstile solving via Peak.fo for srnky.com / clksz.com / oii.la (proxy optional)
- Keep-alive ping every 10 min (prevents Render free tier sleep)
- SQLite session files are left intact for SQLite's own WAL recovery
- **Movies4u / m4ulinks resolvers** — extracts quality/language groups and supported DDL mirrors, with nested bypass through m4ulinks/hubcloud/mirror pages
- **SkyMoviesHD** — PHP search form support, relative `movie/...html` link extraction, homepage/index deep-scrape, exact-host `/bypass`, and `/watch` routing

---

## ***Supported Sites***

> Status snapshot updated: **29-12-2026**. Dates below reflect the repository's existing reports and fixture-verified resolver additions; they are not a guarantee of current live availability.

> **Working** means a live check was reported successful on the date shown. **Broken** means a reproducible live failure is known. **Untested** means no recent live check is recorded. Offline fixture tests do not update live status.

Provider matching is suffix-agnostic for supported branded hostnames: changing a provider's TLD (including multi-label suffixes) does not require a new route, and resolvers use the input hostname when the provider flow supports it. Integrations with canonical API or alias hosts continue to use those provider-specific endpoints; recognizing a hostname variant does not guarantee that the remote service has deployed that variant.

<details>
<summary><b>Shortener Sites</b> — click to expand</summary>

> All shorteners below use dedicated bypass functions. The old generic `transcript()` method (POST /links/go) is broken across the board as of 2026 due to CSRF/Cloudflare protection being added to all sites.

| Shortener | Status | Last Verified |
|:----------|:------:|:-------------:|
| `aylink.co` · `ay.live` | Working | 30-09-2026 |
| `appurl.io` | Untested | — |
| `bit.ly` · `tinyurl.com` · `shorturl.at` · `t.ly` | Working | 30-09-2026 |
| `boost.ink` · `mboost.me` · `bst.gg` | Working | 30-09-2026 |
| `cpmlink.co` · `cpmlink.pro` · `cpm.link` | Working | 30-09-2026 |
| `direct-link.net` · `linkvertise.com` · `lootlinks.co` · `lootlabs.io` · `lv-linkvertise.com` | Working | 26-09-2026 |
| `disk.yandex.ru` · `yandex.com` | Untested | — |
| `dropbox.com` | Untested | — |
| `earnlinks.in` | Working | 30-09-2026 |
| `greenmotors.club` | Working | 26-09-2026 |
| `gplinks.co` · `gplinks.in` | Working | 02-10-2026 |
| `gyanilinks.com` · `gtlinks.me` | Untested | — |
| `justpaste.it` | Untested | — |
| `just2earn.com` | Resolver added; live request blocked by Cloudflare, flow unverified | 07-10-2026 |
| `linksxyz.in` | Untested | — |
| `liteurl.in` · `mvurl.site` | Working | 30-09-2026 |
| `mediafire.com` | Untested | — |
| `ouo.io` · `ouo.press` | Working (resolves supplied OuO URL to Get-To) | 07-10-2026 |
| `rslinks.net` | Untested | — |
| `shareus.io` · `shrs.link` | Untested | — |
| `shrdsk.me` | Untested | — |
| `shortxlinks.in` · `shortxlinks.com` | Working | 01-10-2026 |
| `shrinkme.click` · `shrinkme.io` | Working | 30-09-2026 |
| `srnky.com` · `clksz.com` · `oii.la` | Working | 01-10-2026 |
| `surl.li` | Untested | — |
| `thinfi.com` | Untested | — |
| `try2link.com` | Untested | — |
| `vplink.in` · `vplinks.in` | Broken (CF Rocket Loader gates unlock JS on the final vplink page; partner chain techmint→bcsakhi completes correctly but cf_clearance cookie requires a real browser) | 08-10-2026 |
| `arolinks.com` | Broken (Cloudflare Bot Management upgraded — JS challenge now mandatory on every visit, cloudscraper's IUAM solver insufficient) | 08-10-2026 |
| `antibypass.koyeb.app` | Working (JS `finalUrl` extraction via vplink.in referer) | 07-10-2026 |
| `exeygo.com` | Partial (CakePHP adLinkFly; Turnstile POST returns 500 — not fully bypassable) | 07-10-2026 |
| `get-to.link` | Working (Peak-backed Cloudflare continuation + download mirrors) | 07-10-2026 |

</details>

<details>
<summary><b>File Hosters</b> — click to expand</summary>

| Hoster | Status | Last Verified |
|:-------|:------:|:-------------:|
| `1fichier.com` | Untested | — |
| `drive.google.com` | Untested | — |
| `filecrypt.co` | Untested | — |
| `gofile.io` | Untested | — |
| `krakenfiles.com` | Untested | — |
| `mediafire.com` | Untested | — |
| `nexdrive.fit` | Working | 02-10-2026 |
| `onedrive.live.com` · `1drv.ms` · `sharepoint.com` | Untested | — |
| `pixeldrain.*` (any valid DNS suffix) | Working (API metadata validation + direct download URL) | 07-10-2026 |
| `pornhub.com` | Working | 27-09-2026 |
| `streamtape.com` | Untested | — |
| `terabox.*` (many domains) | Working | 27-09-2026 |
| `we.tl` · `wetransfer.com` | Untested | — |
| `disk.yandex.ru` | Untested | — |

</details>

<details>
<summary><b>Site Search Providers</b> — click to expand</summary>

`/search` queries the providers below concurrently. A registered search function
means the bot can query that provider; it does not guarantee that the site is
reachable or that a particular title will be found. Results are capped by the
combined search limit.

| Provider | Search method | Status |
|:---------|:--------------|:-------|
| `hdhub4u.*` | WordPress REST API with host fallbacks | Registered; live availability varies |
| `vegamoviez.*` | Typesense JSON endpoint with HTML fallback | Registered; live availability varies |
| `extraflix.mobi` | Typesense JSON endpoint and rotating subdomain fallbacks | Registered; live availability varies |
| `filmyfly.*` | JSON search API, discovered from the site when needed | Registered; live availability varies |
| `4khdhub.*` | WordPress search | Registered; live availability varies |
| `hdwebmovies.*` | WordPress search | Registered; live availability varies |
| `bollyflix.*` | WordPress search | Registered; live availability varies |
| `movies4u.*` | WordPress search form | Registered; live availability varies |
| `new7.skymovieshd.clinic` | PHP search form with homepage latest-links fallback | Live-checked 29-12-2026; results depend on site content |
| `ddl.dudux.lol` | Native JSON posts API | Registered; live availability varies |
| `rogmovies.*` | WordPress search | Registered; live availability varies |

</details>

<details>
<summary><b>DL Index / Scraper Sites</b> — click to expand</summary>

| Site | Status | Last Verified |
|:-----|:------:|:-------------:|
| `4khdhub.one` | Working | 27-09-2026 |
| `cinevood.*` | Untested | — |
| `archive.toonworld4all.me` | Working | 30-09-2026 |
| `dotflix.store` · `dtflix.ink` | Working | 02-10-2026 |
| `eonmovies.click` (`/dl/` · `/links/`) | Working | 02-10-2026 |
| `extraflix.mobi` | Working (Linkshub/DriveHub mirrors) | 07-10-2026 |
| `bollyflix.gd` · `bollyflix.in` · `bollyflix.com` | In progress (DDL mirror scraper; unverified) | 07-10-2026 |
| `hdwebmovies.live` | Working (TMBCloud quality/episode scraper) | 07-10-2026 |
| `filmyfly.army` · `filmyfly.io` · `filmyfly.in` · `filmyfly.com` | Working (Linkmake/filesdl scraper) | 07-10-2026 |
| `filmyfiy.mov` | In progress (FilmyFly-compatible Linkmake/filesdl scraper; live host reset) | 07-10-2026 |
| `filmycab.fyi` | In progress (FilmyFly-compatible Linkmake/filesdl scraper; live host reset) | 07-10-2026 |
| `*.drivehub.dad` | Peak Turnstile secure-mirror resolver (live flow unverified) | 07-10-2026 |
| `*.vifix.site/file/...` | Working (delegates to matching `new4.gdflix.io` file) | 07-10-2026 |
| `cyberloom.best/l/...` | Working (redirect chain + signed CDN link) | 07-10-2026 |
| `link.xdmovies.wtf` | Peak Turnstile attempted; downstream still Cloudflare-protected | 07-10-2026 |
| `buzzheavier.com` | Working (`/download` + `Hx-Redirect`) | 07-10-2026 |
| `vikingfile.com` | Peak Turnstile resolver | 07-10-2026 |
| `extralink.cc` | Working (`/download` session + `/wk` redirect) | 07-10-2026 |
| `links.linkshub.fun` | Working (DriveHub/HubDrive mirror scraper) | 07-10-2026 |
| `katlinks.in` | Working (WordPress mirror scraper) | 07-10-2026 |
| `*.movies4u.*` | Search form + fixture-tested resolver (preserves quality/language groups; nested bypass supported) | 25-12-2026 |
| `m4ulinks.xyz` · `ddl.dudux.lol` | Fixture-tested (extracts supported DDL mirrors; nested bypass follows supported outbound mirrors) | 25-12-2026 |
| `tmbcloud.*` | Resolver registered; live status untested | — |
| `rogmovies.*` | Resolver and site search registered; live status untested | — |
| `hubcdn.club` · `hubcdn.wiki` | Working (encoded R2 redirect) | 07-10-2026 |
| `vcloud.fit` · `vcloud.beer` | Working (double-encoded token/R2 mirror) | 07-10-2026 |
| `azonahub.biz` (TOXcloud — `cloud.azonahub.biz` · `short.azonahub.biz`) | Working | 02-10-2026 |
| `hblinks.lol` | Working | 27-09-2026 |
| `hdhub4u.*` | Working (new1 timeout fallback to new2) | 07-10-2026 |
| `hindianimeszone.com` (`/download1.php`) | Working (Peak Turnstile verification + mirror extraction) | 07-10-2026 |
| `kayoanime.com` | Untested | — |
| `skymovieshd.*` | Host-label resolver; `new7.skymovieshd.clinic` live-checked for search and movie/homepage bypass; `/watch` routing fixture-tested | 29-12-2026 |
| `toonworld4all.*` | Untested | — |
| `sharespark.cfd` | Untested | — |
| `1tamilmv.*` | Untested | — |

</details>


<details>
<summary><b>GDrive / DDL Index Sites</b> — click to expand</summary>

| Site | Status | Last Verified |
|:-----|:------:|:-------------:|
| `appdrive.*` | Resolver registered; previously live-checked | 27-09-2026 |
| `drivefire.*` | Resolver registered; previously live-checked | 27-09-2026 |
| `drivehub.*` | Resolver registered; live status unverified | — |
| `drivecloud.*` · `filebee.*` (`/file/...`) | Pass-through; returns the supplied URL unchanged | 07-10-2026 |
| `dotflix.*` · `dtflix.*` (`/share...`) | Resolver registered; live status unverified | — |
| `eonmovies.*` (`/dl/...` · `/links/...`) | Resolver registered; live status unverified | — |
| `filesdl.*` | Resolver registered; live status unverified | — |
| `gdflix.*` | Resolver registered; previously live-checked | 27-09-2026 |
| `vifix.*` (`/file/...`) | Rewrites to the matching `new4.gdflix.io` file route; live status unverified | — |
| `gdtot.*` | Resolver registered; live status unverified | — |
| `gdshare.*` · `gcloud.*` (`/download/...`) | AJAX-to-Google-CDN resolver with FilePress fallback; previously live-checked | 07-10-2026 |
| `filepress.*` · `pressbee.*` | Resolver registered; live status unverified | — |
| `hubcloud.*` | Resolver registered; previously live-checked | 30-09-2026 |
| `hubdrive.*` | Resolver registered; previously live-checked | 27-09-2026 |
| `katdrive.*` | Resolver registered; live status unverified | — |
| `multiup2.*` · `goflix.*` · `multiup.*` (`/en/mirror/...` on the latter two) | Mirror-list resolver registered; live status unverified | — |
| `sharer.*` | Resolver registered; live status unverified | — |
| `cloud.azonahub.*` · `short.azonahub.*` (TOXcloud) | Resolver registered; previously live-checked | 02-10-2026 |
</details>

---

## ***Resolver Testing***

Offline resolver regressions use recorded/sanitized HTTP fixtures and are safe
for CI; they do not contact shortener sites. Run the unittest suite with:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

To check a resolver against a live link, run its separate manual smoke check.
For example, see [the MediaFire live check](tests/live_mediafire.py). Live
checks are intentionally excluded from CI because site behavior, rate limits,
and network access change independently of the code. Fixture replay and the
live status table answer different questions: passing replay means the code
still handles the recorded flow, not that the live site still matches it.
Contributor instructions for adding fixtures and running manual checks are in
[CONTRIBUTING.md](CONTRIBUTING.md).

### Session database recovery

When upgrading from FZBypassBot, stop the bot and rename `FZ.session` to
`VexoraBypassBot.session`. Rename any matching `FZ.session-shm` and
`FZ.session-wal` files to the corresponding `VexoraBypassBot` names as well;
only rename files that exist. If startup reports
`sqlite3.OperationalError: no such table: version`, move the new session files
aside and start the bot again to create a fresh session. Do not move WAL/SHM
files while the bot is running; SQLite uses them to recover pending changes.

---

## ***How It Works***

For a detailed breakdown of each resolver's HTTP flow, see [**RESOLVERS.md**](RESOLVERS.md).

---

## ***Telegram Commands***

Command suffixes are controlled by `CMD_SUFFIX`; for example `CMD_SUFFIX=1`
makes `/bypass` become `/bypass1`.

| Command | Access | Purpose |
|:--------|:------:|:--------|
| `/bypass <url>` or `/bp <url>` | Owner / authorized chats/topics | Resolve one URL, including nested scraper/mirror chains |
| `/search <title> [year]` | Owner / authorized chats/topics | Search all supported index sites concurrently, bypass found movie pages, and return terminal links |
| `/watch add <site_url> <channel_id> [minutes]` | Owner | Add/update a site watcher; default interval is 10 minutes |
| `/watch list` | Owner | List active/paused watchers |
| `/watch remove <site_url>` | Owner | Remove a watcher |
| `/watch pause <site_url>` / `/watch resume <site_url>` | Owner | Pause/resume without losing history |
| `/apikey new <label> [days]` | Owner | Create an HTTP API key |
| `/apikey list` | Owner | List API keys |
| `/apikey revoke <key_id>` | Owner | Revoke an API key |
| `/stats` | Owner / authorized chats/topics | Bot/system resource statistics |
| `/log` | Owner | Recent bot log output |
| `/help` | Everyone | Command help |
| `/start` | Everyone | Bot introduction |
| `/restart` | Owner | Restart the bot process |
| `/bash <command>` / `/shell <command>` | Owner | Owner-only shell/executor commands |

Auto-bypass mode can also process URL entities in messages/channels when
`AUTO_BYPASS=True` or when the configured authorization filters allow it.

---

## ***Search Flow***

Telegram `/search` and HTTP `POST /search` use the same `search_all_sites()` engine.

1. The title/year is parsed.
2. `_SEARCH_SITES` functions run concurrently.
3. Each site uses its native search method:
   - WordPress `/?s=<query>` search forms
   - WordPress REST API posts
   - Typesense JSON search proxies
   - FilmyFly/Dudux JSON APIs
   - SkyMoviesHD PHP `search.php?search=<query>&cat=All`
   - Slug probing fallback
4. The extractor resolves relative links against the searched host.
5. Same-host movie page links are filtered by title/year word overlap.
6. Results are deduplicated and combined round-robin.
7. `search_all_sites()` returns at most 10 hits by default.
8. Telegram `/search` resolves found movie pages concurrently.
9. Each searched page has an independent 90-second deadline.
10. Nested resolver output is followed through scraper HTML, lists, bare URLs,
    and intermediate mirrors. Each nested hop has a 25-second deadline.
11. Nested resolution is capped at depth 3 and 20 unique links to prevent
    runaway expansion.

SkyMoviesHD search currently uses:

```text
https://new7.skymovieshd.clinic/search.php?search=<query>&cat=All
```

The live PHP search endpoint may return no movie links for some titles. In that
case the search function falls back to the homepage's latest-movie links.

HTTP `POST /search` returns page URLs only. HTTP
`POST /search-and-bypass` performs the search and resolves each page URL.

---

## ***Site Watcher (`/watch`)***

`/watch add <site_url> <channel_id> [interval_minutes]` stores a watcher in the
same SQLite/PostgreSQL database used by API keys.

The background poller:

1. Fetches the configured site homepage/index.
2. Extracts same-host post URLs.
3. Resolves relative links against the watched site URL.
4. Deduplicates posts against `seen_posts`.
5. Selects a scraper from the watched hostname.
6. Resolves new posts and sends the output to the channel.

SkyMoviesHD watchers use the SkyMoviesHD scraper. Relative
`movie/...html` links are converted to absolute URLs before polling.

The watcher currently has dedicated routing for:

- HDHub4u-compatible sites
- ExtraFlix
- VegaMovieZ
- SkyMoviesHD

Unknown hostnames default to the HDHub4u-compatible scraper.

---

## ***HTTP API***

The HTTP API server exposes the bot's bypass/search engine to external bots and
scripts. Every POST request requires an API key in either:

```text
X-API-Key: <key>
```

or:

```json
{"api_key": "<key>", "...": "..."}
```

Create/manage keys with `/apikey`.

| Endpoint | Method | Purpose |
|:---------|:------:|:--------|
| `/` | GET | Health check |
| `/status` | GET | Uptime and proxy pool stats |
| `/bypass` | POST | Resolve one URL |
| `/bypass/batch` | POST | Resolve multiple URLs concurrently (maximum 20) |
| `/search` | POST | Search supported sites and return movie page URLs |
| `/search-and-bypass` | POST | Search, resolve each page, and return links/raw output |

Example:

```bash
curl -X POST http://localhost:8080/bypass \
  -H "X-API-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://new7.skymovieshd.clinic/movie/example.html"}'
```

Search example:

```bash
curl -X POST http://localhost:8080/search \
  -H "X-API-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"title":"Brother","year":"2024","type":"movie"}'
```

The API returns structured JSON errors and HTTP status codes such as 400, 401,
403, 404, 429, 503, and 500. Resolver queue overload uses 429/503 with
`Retry-After` where applicable.

---

## ***Proxy Setup***

Some sites (e.g. `shrinkme.click`, `ouo.press`) block datacenter IPs via Cloudflare. You can configure proxies either directly via **Webshare Proxy API** (recommended) or via a manual **`PROXY_URL`** list.

### 1. Webshare Proxy API (Auto-fetch & Multi-API Rotation)
Supports one or multiple Webshare API tokens (`api1, api2, api3, ...`).
The bot automatically and randomly chooses an API key, fetches its proxies, and randomly selects a proxy from that API's pool. Proxies are cached in memory and refreshed automatically in the background.

```env
# Comma-separated list of Webshare API keys:
WEBSHARE_API_KEY=key1,key2,key3,key4
# OR
WEBSHARE_API_KEYS=key1,key2,key3,key4

# Or individual numbered variables:
WEBSHARE_API_KEY_1=key1
WEBSHARE_API_KEY_2=key2
WEBSHARE_API_KEY_3=key3

# Optional: mode ("direct" [default] or "backbone")
WEBSHARE_MODE=direct

# Optional: cache refresh interval in seconds (default: 1800, i.e. 30 minutes)
WEBSHARE_REFRESH_INTERVAL=1800
```

### 2. Manual Proxy List (`PROXY_URL`)
If not using Webshare, or as a fallback:

```env
PROXY_URL=host:port:user:pass,host:port:user:pass,...
```

Both formats are supported:
- `host:port:user:pass` — compact (from proxy providers)
- `http://user:pass@host:port` — standard URL format

Proxies are rotated randomly per request.

---

## ***Peak Setup (Turnstile Shorteners)***

`srnky.com`, `clksz.com`, and `oii.la` (shrinkearn.com / adLinkFly platform) gate every link behind a Cloudflare Turnstile widget. Bypassing is done entirely via pure HTTP — no browser required. You need:

1. A **Peak.fo API key** — set `PEAK_API_KEY`. Get one free (1,000 solves) at [peak.fo](https://peak.fo).
2. (Optional) A **residential proxy** — set `PROXY_URL`. Helps if your server IP is flagged by Turnstile or advertisingcamps.com. The proxy is passed to Peak so the solved token is tied to the same IP as subsequent requests.

```
PEAK_API_KEY=pk_your_key_here
PROXY_URL=host:port:user:pass   # optional but recommended on shared hosting
```

Without `PEAK_API_KEY` set, the bot raises a clear error rather than silently failing.

---

## ***Terabox Setup***

Terabox links are resolved in order: **grabx-api → terabox-downloader-api → TERA_COOKIE**

### 1. Via grabx-api *(Recommended)*

Deploy [grabx-api](https://github.com/MeherMankar/grabx-api) and set `GRABX_API_URL`. Also handles PornHub.

### 2. Via terabox-downloader-api *(Fallback)*

Deploy [terabox-downloader-api](https://github.com/MeherMankar/terabox-downloader-api) and set `TERABOX_API_URL`.

### 3. Direct cookie bypass *(Last resort)*

Set `TERA_COOKIE` to your Terabox `ndus` cookie value.

**Getting your `ndus` cookie:** Log in to terabox.com → DevTools → Application → Cookies → copy `ndus`.

---

## ***Deploy***

### Render / Koyeb / Heroku
Use [pyTele-Loader](https://github.com/SilentDemonSD/pyTele-Loader):
- `REPO_URL`: `https://github.com/MeherMankar/VexoraBypassBot`
- `REPO_BRANCH`: `main`
- `START_CMD`: `bash start.sh`

On Render/Koyeb deploy as a **Web Service** — the bot serves a health page on `$PORT`.
API keys and site watchers share one database. SQLite is the default; set
`DATABASE_URL` (or `NEON_DATABASE_URL`) to a Neon PostgreSQL connection string
to use Neon instead. If using SQLite on an ephemeral host, attach persistent
storage and set `VEXORABYPASSBOT_DB_PATH` to a file on that volume (for example,
`/data/api_keys.db`) to retain data across container replacements.
Resolver work is capped at 8 concurrent jobs with up to 32 queued; excess
Telegram links receive a retry message, and API overload returns HTTP 429 or
503 with `Retry-After`. Redis is not required for this protection. Use a
Redis-backed durable queue only if you later split resolution into separate
worker processes and need jobs to survive restarts.

### VPS / Docker
```bash
git clone https://github.com/MeherMankar/VexoraBypassBot && cd VexoraBypassBot
docker build . -t vexorabypassbot
docker volume create vexorabypassbot-data
docker run -v vexorabypassbot-data:/data -e VEXORABYPASSBOT_DB_PATH=/data/api_keys.db vexorabypassbot
```

---

## ***Config***

Copy `sample_config.env` → `config.env` and fill in:

| Variable | Required | Description |
|:---------|:--------:|:------------|
| `BOT_TOKEN` | ✅ | Telegram bot token from BotFather |
| `API_ID` | ✅ | From https://my.telegram.org |
| `API_HASH` | ✅ | From https://my.telegram.org |
| `OWNER_ID` | ✅ | Your Telegram user ID |
| `AUTH_CHATS` | ➖ | `chat_id:topic_id` pairs, space-separated |
| `AUTH_CHANNELS` | ➖ | Channel IDs for auto-bypass, space-separated |
| `AUTO_BYPASS` | ➖ | `True` for auto-bypass mode, default `False` |
| `CMD_SUFFIX` | ➖ | Suffix for commands (e.g. `1` → `/bypass1`) |
| `GRABX_API_URL` | ➖ | grabx-api URL for Terabox + PornHub |
| `GRABX_API_KEY` | ➖ | grabx-api key |
| `TERABOX_API_URL` | ➖ | terabox-downloader-api URL (fallback) |
| `TERA_COOKIE` | ➖ | Terabox `ndus` cookie (last resort) |
| `PEAK_API_KEY` | ➖ | Peak.fo key for Turnstile shorteners — [Setup ↗](#peak-setup-turnstile-shorteners) |
| `WEBSHARE_API_KEY` / `WEBSHARE_API_KEYS` | ➖ | Webshare proxy API token(s) (supports multiple APIs) — [Setup ↗](#1-webshare-proxy-api-auto-fetch--multi-api-rotation) |
| `PROXY_URL` | ➖ | Comma-separated residential proxies — [Setup ↗](#proxy-setup) |
| `GDTOT_CRYPT` | ➖ | GdToT cookie |
| `HUBDRIVE_CRYPT` | ➖ | HubDrive cookie |
| `KATDRIVE_CRYPT` | ➖ | KatDrive cookie |
| `DRIVEFIRE_CRYPT` | ➖ | DriveFire cookie |
| `LARAVEL_SESSION` | ➖ | sharer.pw cookie |
| `XSRF_TOKEN` | ➖ | sharer.pw cookie |
| `DIRECT_INDEX` | ➖ | GDrive fast index URL |
| `BYPASS_API_URL` | ➖ | Puppeteer/Chromium link-bypass API URL used for vplink resolution |
| `PORT` | ➖ | Health server port, default `8080` |
| `DATABASE_URL` / `NEON_DATABASE_URL` | ➖ | PostgreSQL connection URL (e.g. Neon); when set, use PostgreSQL instead of SQLite |
| `VEXORABYPASSBOT_DB_PATH` | ➖ | SQLite database path; use a persistent volume path on ephemeral hosts |
| `WEBSHARE_MODE` | ➖ | Webshare proxy mode: `direct` (default) or `backbone` |
| `WEBSHARE_REFRESH_INTERVAL` | ➖ | Webshare proxy cache refresh interval in seconds, default `1800` |
| `UPSTREAM_REPO` | ➖ | Fork URL for auto-update |
| `UPSTREAM_BRANCH` | ➖ | Branch for auto-update, default `main` |
| `ALLOW_SELF_UPDATE` | ➖ | Allow runtime git reset inside containers, default `false` |
| `GOFILE_WT_SALT` | ➖ | Override gofile.io websiteToken salt if rotated |

---

## ***Credits***
- `MeherMankar` — maintainer & contributor
- `SilentDemonSD` — original developer (Base repo)
- `bipinkrish/Link-Bypasser-Bot` — many scripts adapted and modified
- `IndraYuda13/shortlink-bypass-bot` — shrinkme MrProBlogger chain discovery + lnbz.la article-chain flow reference (loanbixby callback mechanism)
- `KaramelliS/shortlink-bypass` — aylink/cpmlink token flow reference
