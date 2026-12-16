# 100 apps, researched by an agent

Take-home for the Composio AI Product Ops internship. The deliverable is the single
page in `site/index.html`: findings, patterns, the agent, and the accuracy check.

## What is in here

```
agent/apps.json          the 100 apps from the assignment (10 categories x 10)
agent/discover.py        ranks search results into documentation URLs per app
agent/fetch.py           HTTP GET -> title, meta description, readable text
agent/classify.py        the rules: auth methods, self-serve vs gated, API surface
agent/research2.py       multi-page classification + cross-checks
agent/run2.py            pass 2: discovery -> fetch -> classify
agent/pipeline.py        the agent: adds browser fallback, MCP search, confidence
agent/score.py           scores each pass against the hand-checked sample
agent/audit.json         the 15 apps read by hand, with what was true
agent/data/              cached search results, fetched pages, results, accuracy
build_page.py            renders site/index.html from the verified results
site/index.html          the deliverable
```

## Run it

Python 3.10 with `requests` and `beautifulsoup4`. No API keys are needed for the
agent itself. The raw page caches are not committed: vendor documentation pages
contain example API keys and bot tokens, and GitHub push protection refuses
them. `agent/run2.py` rebuilds the caches; the derived results, the audit and the
accuracy numbers in `agent/data/` are committed.

```bash
cd agent
python3 pipeline.py     # rebuild data/results_final.json from the caches
python3 score.py        # accuracy of each pass against audit.json
cd ..
python3 build_page.py   # rebuild site/index.html
```

`run2.py` (re-fetching documentation) only needs to run when the caches are stale:

```bash
cd agent && python3 run2.py
```

To research a different list, replace `agent/apps.json` and delete
`agent/data/search_cache.json`, `agent/data/mcp_cache.json` and `agent/data/pages2/`.
The search step calls a web-search API; the cache in this repo is the output of
those queries, kept so the numbers in the page can be reproduced exactly.

## How it works

1. **Discover.** One search per app ("<app> API authentication documentation"),
   ranked by URL shape, vendor domain and title. Aggregators, blogs and code
   hosts are dropped.
2. **Read.** Up to three documentation pages plus the pricing page per app.
   Where plain HTTP was refused (403, JS-only shells) the page was read through
   a real browser and cached in `agent/data/browser/`.
3. **Classify.** Weighted keyword rules, deliberately transparent: OAuth / API
   key / Basic / Bearer / JWT / HMAC / SAML for auth; free, trial, sandbox vs
   contact-sales, approval, partner for access; REST / GraphQL / webhooks and
   endpoint counts for the API surface.
4. **Cross-check.** Two pages are classified independently and disagreement
   lowers confidence. A second search ("<app> MCP server") decides MCP, and only
   the vendor's own domain counts as official.

## Accuracy

`agent/score.py` compares three passes against the 15-app hand-checked sample
(45 judgements): 51.1% naive, 91.1% after search discovery and pricing pages,
100% after the browser fallback, the MCP search and rule fixes drawn from the
misses. The 100% is in-sample: the same 15 apps were used to fix the rules.
Thirteen apps have no documentation row because every fetch failed; the page
says so instead of guessing.
