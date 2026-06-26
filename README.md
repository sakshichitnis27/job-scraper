# Vismay Job Scraper

Local Python scraper for selected public career portals. It fetches public job pages or JSON endpoints, stores raw snapshots, normalizes jobs into one schema, scores them for role/skill/visa/relocation signals, and writes JSON, CSV, markdown digest, and run reports.

This is meant for finding software/product/data roles where the posting may mention visa sponsorship, relocation support, or global hiring. Company inclusion is a lead, not a guarantee; every job is still checked by the matcher.

## Setup

This project uses the shared ovo Python environment:

```bash
/home/app/ovo/.venv/bin/python
```

Do not create a local `job_scraper/.venv`. Install or update dependencies only from the workspace root:

```bash
cd /home/app/ovo
make deps
make lock
```

Then configure scraper environment values from the scraper directory if needed:

```bash
cd /home/app/ovo/job_scraper
cp .env.example .env
```

## Run

Run all configured companies, keep matched software jobs posted in the last 26 hours, and send concise Telegram links:

```bash
cd /home/app/ovo
make job_scraper
```

The command uses the shared ovo venv, skips slow `robots.txt` checks, and sends every fresh job link through the workspace `make notify` command.

Print the latest output counts and report paths from the scraper directory:

```bash
cd /home/app/ovo/job_scraper
make latest
```

## Freshness

The workspace `make job_scraper` command keeps only matched jobs with a parsed `posted_at` timestamp from the last 26 hours. Jobs without a parsed posted date are excluded.

For the normal job-link run, use only:

```bash
cd /home/app/ovo
make job_scraper
```

## Companies and Sources

Default `all` runs only active sources that have a scraper/endpoint expected to return real public jobs. Watchlist-only sources are still callable with `--company`, but they are intentionally excluded from `all` until they expose current jobs or a stable feed.

Core targets:

- `apple` - official careers search
- `microsoft` - official careers search
- `nvidia` - official careers search
- `amazon_eu` - Amazon Jobs API, Europe countries only

Visa sponsor targets with country-scoped scraping:

- `sap` - Germany, official SAP jobs search
- `deliveryhero` - Germany, SmartRecruiters
- `zalando` - Germany, official Zalando jobs search
- `datadog` - France, Greenhouse
- `criteo` - France, official Criteo careers page
- `booking` - Netherlands, Booking.com iCIMS/Jibe API
- `spotify` - Sweden, Lever
- `bolt` - Estonia, official Bolt careers page

Global remote and contract-oriented sources:

- `remoteok`
- `remotive`
- `arbeitnow`
- `weworkremotely`
- `gitlab`
- `automattic`
- `deel`
- `grafana`
- `clickhouse`
- `supabase`
- `zapier` - Ashby
- `dropbox`
- `percona`
- `pleo` - Ashby

Greenhouse-backed sources verified with public job-board endpoints:

- `adyen`
- `affirm`
- `airtable`
- `algolia`
- `anthropic`
- `asana`
- `block`
- `brex`
- `calendly`
- `celonis`
- `chime`
- `circleci`
- `clickhouse`
- `cloudflare`
- `cockroachlabs`
- `couchbase`
- `commercetools`
- `contentful`
- `databricks`
- `datadog`
- `dataiku`
- `discord`
- `doordash`
- `dremio`
- `dropbox`
- `duolingo`
- `figma`
- `getyourguide`
- `gocardless`
- `grafana`
- `groww`
- `instacart`
- `intercom`
- `jfrog`
- `launchdarkly`
- `luno`
- `lyft`
- `mattermost`
- `mirakl`
- `mongodb`
- `monzo`
- `mozilla`
- `n26`
- `neo4j`
- `netlify`
- `okta`
- `phonepe`
- `pinterest`
- `planetscale`
- `postman`
- `reddit`
- `remote`
- `robinhood`
- `roblox`
- `slice`
- `stripe`
- `sumup`
- `tailscale`
- `thoughtworks`
- `tines`
- `traderepublic`
- `truelayer`
- `twilio`
- `typeform`
- `vercel`
- `webflow`
- `wolt`

Other configured sources:

- `deel`
- `supabase`
- `zapier`
- `remoteok`
- `remotive`
- `arbeitnow`
- `weworkremotely`
- `airbnb`
- `gitlab`
- `automattic`
- `canonical`
- `elastic`
- `percona`
- `yahoo`

SmartRecruiters-backed sources:

- `wise`
- `deliveryhero`
- `visa`

SmartRecruiters sources are wired in. The run targets pass `--ignore-robots` so these sources are included in the normal job-link run.

Ashby-backed sources:

- `zapier`
- `pleo`

Portal adapters store the portal name in the `company` field and the actual hiring company in `team`, so exports remain grouped by source while still showing the employer.

`yahoo` uses Yahoo's official careers search endpoint and returns Workday apply links. `mozilla` is a Greenhouse-backed source.

Watchlist-only sources:

- `personio` - public XML feed currently exposes only stale engineering rows outside the freshness smoke window
- `snowflake` - Phenom-backed page; no stable server-readable feed confirmed from this environment
- `duckduckgo` - public hiring page did not expose job cards or a public ATS feed from this environment
- `venmo` - redirects into PayPal-family jobs that returned an edge challenge from this environment
- `coinbase` - Greenhouse public board currently returned zero jobs
- `temporal` - Ashby public board currently returned zero jobs

Run a watchlist source manually when you want to re-check it:

```bash
/home/app/ovo/.venv/bin/python -m src.smoke --company personio --max-age-days 365 --max-jobs 10 --ignore-robots
```

## Outputs

- Raw snapshots: `data/raw/{company}/latest_{label}.{ext}`
- Per-source normalized samples: `data/normalized/latest_{company}_sample.json`
- Normalized output: `data/normalized/latest.json`
- Matched JSON: `data/matched/matched_jobs.json`
- Matched CSV: `data/matched/matched_jobs.csv`
- Digest: `data/matched/digest.md`
- Run report: `artifacts/run_reports/latest.md`

New runs overwrite these `latest` files instead of creating timestamped copies. Existing old timestamped files may remain on disk until you remove them manually.

## Telegram

The workspace target sends every fresh job link through the existing notifier command:

```bash
cd /home/app/ovo
make job_scraper
```

The scraper does not read Telegram credentials directly; `/home/app/ovo/bin/notify.py` handles that.

## Tests

```bash
make test
```

## Live Smoke Check

Use this when changing adapters or adding a large company batch. It fetches a small batch per configured source, tries to find one eligible sample from the last year, includes jobs whose portal does not expose `posted_at`, disables Telegram, and writes a report:

```bash
make smoke-live
```

Report path:

```bash
artifacts/smoke_reports/latest.md
```

For a hard gate, use:

```bash
make smoke-live-strict
```

Keep this separate from `make test`. The live smoke check depends on external career sites, network access, `robots.txt`, rate limits, Cloudflare/edge behavior, and whether a company currently has any public openings. Normal unit tests stay deterministic and network-free.

## Notes

- The scraper respects `robots.txt` by default.
- Requests use a polite per-host delay and retries.
- `amazon_eu` uses Amazon Jobs `search.json` with `normalized_country_code[]` filters for Europe-only results.
- `percona` uses Percona's official careers page because Percona is not exposed through a verified Greenhouse or Lever board.
- `remoteok` uses `https://remoteok.com/api`; keep Remote OK attribution/link-back in downstream displays.
- `remotive` uses `https://remotive.com/api/remote-jobs`; Remotive asks for source attribution and low request frequency.
- `arbeitnow` uses `https://www.arbeitnow.com/api/job-board-api`; it is Europe-focused, includes remote flags, and supports visa-sponsorship filtering if we later add a dedicated mode.
- `weworkremotely` uses `https://weworkremotely.com/remote-jobs.rss`; WWR asks for attribution when displaying feed jobs.
- Wellfound was checked for remote/contract scraping, but `https://wellfound.com/jobs` returned an anti-bot/interstitial page rather than public job listings. Do not rely on it from the server scraper unless a stable official API or approved integration is added.
- Microsoft and NVIDIA use discovered Eightfold search/detail endpoints and skip when `robots.txt` disallows them.
- Elastic uses the public CSRF-protected app-search endpoint used by its careers page. If that flow fails, the adapter writes a raw `manual_follow_up_needed` status instead of inventing results.
- Provider-backed source definitions live in `src/source_registry.py`. For future 1000+ company expansion, add Greenhouse, Lever, and SmartRecruiters companies there instead of creating one adapter class per company.
- Editable company and keyword defaults live in `src/constants.py`.
- Storage is behind a small `StorageBackend` protocol. `LocalStorage` is the default, and a Cloudflare R2-compatible implementation can be added later without changing adapters.
