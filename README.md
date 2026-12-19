# 100 Apps, Researched by an Agent

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776AB.svg?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Agent](https://img.shields.io/badge/pipeline-search%20%E2%86%92%20fetch%20%E2%86%92%20classify%20%E2%86%92%20verify-0b5fff.svg)](#system-architecture)
[![Accuracy](https://img.shields.io/badge/sample%20accuracy-51.1%25%20%E2%86%92%2091.1%25%20%E2%86%92%20100%25-brightgreen.svg)](#accuracy-and-verification)
[![Apps](https://img.shields.io/badge/apps-100%20across%2010%20categories-orange.svg)](#the-research-set)
[![Hand-checked](https://img.shields.io/badge/hand--checked-15%20apps%20%2F%2045%20judgements-blueviolet.svg)](#accuracy-and-verification)

> **The case study page: https://gunjannnn30.github.io/composio-app-research/**
>
> For 100 apps, work out how an AI agent would authenticate to each one, whether a developer can get credentials without a sales call, and what the API surface looks like. Find the patterns across all 100. Do it with an agent rather than by hand, and prove the answers are right.

---

## Why I built this

The brief was a take-home for the Composio **AI Product Ops Intern** role, and the honest reason it is worth more than the essay it replaced is that the question behind it is the one every agent platform lives or dies on: **which of these apps can an assistant actually connect to today, and what stops it connecting to the rest?**

That question has three parts, and they are not equally hard:

1. **Authentication.** How does a program prove it is allowed in — OAuth 2.0, a static API key, a personal access token, a signed request?
2. **Access.** Even with the right auth method documented, can a developer *get* credentials, or is it a paid plan, an admin approval, a partner programme or a sales call?
3. **Surface.** Once you are in, is there a documented REST or GraphQL API, webhooks, and an MCP server, or is the "API" a marketing page?

Answering those for 100 apps by hand is a week of reading documentation, and the answer would be a spreadsheet nobody could check. So the deliverable is not the spreadsheet: it is **an agent whose working can be audited**, plus a hand-checked sample that says how often it is right.

Three constraints I set, because each one is what makes the result believable:

- **No paid APIs and no LLM in the loop.** Every field is a transparent keyword rule. A reviewer can open `agent/classify.py` and see exactly why an app was called gated. "The model said so" is not evidence.
- **Every answer carries its source URL.** A row without a documentation URL behind it is marked as such instead of filled in.
- **The accuracy number comes from a file a human filled in by reading docs**, not from the agent grading itself. `agent/audit.json` is 15 apps, 45 judgements, read by hand.

---

## The short version

| Finding | Number |
| :--- | :--- |
| Apps that now ship an MCP server | **90 / 100** (81 on the vendor's own domain, 9 community-built) |
| Apps a developer can start with free or on a trial | **63** |
| Apps gated behind a paid plan, admin approval or a partnership | **20** |
| Apps whose docs never reveal a self-serve path | **17** |
| Apps documenting OAuth 2.0 | **75** |
| Apps documenting a static API key or token | **67** |
| Apps documenting both | **49** |
| Apps with no documented auth method at all | **5** |

The patterns, in one line each:

1. **OAuth 2.0 is the default, not the exception.** The usual shape is OAuth for multi-tenant apps plus a static key for single-account scripts.
2. **Access is the real blocker, not authentication.** A third of the list needs money or permission before a key exists.
3. **Gating clusters by category, not by technology.** Ads, marketplaces and finance are gated by policy; support, CRM and dev-infra are self-serve.
4. **MCP is no longer a differentiator.** 90 of 100 vendors already run one, which moves the value to tool surface, scopes and reliability.

### What the committed results say, field by field

From `agent/data/results_final.json`:

| Verdict | Count | What it means |
| :--- | ---: | :--- |
| `buildable` | 62 | Docs found, an API surface described, and a public self-serve or trial path to credentials. |
| `gated` | 20 | Docs found, but credentials need a paid plan, a partnership or admin approval. |
| `unclear` | 18 | Docs found and auth described, but no public self-serve path was found in the text read. |
| `blocked` | 0 | Nothing was read at all — no row in this run ended here. |

| Access label | Count |
| :--- | ---: |
| `self-serve` | 34 |
| `trial-then-paid` | 29 |
| `partner-or-contact-sales` | 20 |
| `unknown` | 17 |

| MCP finding | Count |
| :--- | ---: |
| `official` (vendor's own domain) | 81 |
| `community` (registry, directory, third-party repo) | 9 |
| `none` | 10 |

---

## The research set

100 apps in 10 categories, 10 each, exactly as listed in the assignment: CRM and Sales, Support and Helpdesk, Communications and Messaging, Marketing / Ads / Email / Social, Ecommerce, Data / SEO / Scraping, Developer / Infra / Data platforms, Productivity and Project Management, Finance and Fintech, and AI / Research / Media-native. The list lives in [`agent/apps.json`](agent/apps.json) so the run is reproducible against the same input.

```json
{ "n": 1, "app": "Salesforce", "hint": "salesforce.com", "category": "1. CRM and Sales" }
```

`hint` is not decoration: it is the domain the pipeline uses to decide whether a documentation page belongs to the vendor or to an aggregator, and whether an MCP server is the vendor's own or a community one.

For each app the agent records: what it does in one line, auth method(s), self-serve vs gated, API surface (REST / GraphQL / webhooks, breadth), whether an MCP server exists and whose it is, a buildability verdict with the blocker, a confidence score, and the documentation URL behind every answer.

---

## Small terms used in this repo

| Term | What it means here |
| :--- | :--- |
| **Agent** | A program that does the research steps by itself: search, fetch, read, classify, cross-check. It is not a chat model writing prose; it is a pipeline with rules, which is the point. |
| **MCP** | Model Context Protocol. A standard way for an AI assistant to call a vendor's tools. "Does this app have an MCP server" is the modern version of "does this app have an API". |
| **Official vs community MCP** | Official means the server is published on the vendor's own domain. Community means a registry (Smithery, mcp.so, Glama, PulseMCP) or a third-party repo. The distinction is decided by domain, not by vibes. |
| **OAuth 2.0** | The redirect-and-consent flow where the user approves access and the app receives a token. The right answer for multi-tenant products. |
| **API key** | A long random string sent with each request. Simple, common, and awkward for anything that acts on behalf of a user. |
| **Personal access token (PAT)** | A key a user generates for themselves, usually with scopes. Common where the API is used by scripts. |
| **Bearer token** | The header format (`Authorization: Bearer …`) most token auth uses. Detected separately because docs often say "bearer" without saying how the token is obtained. |
| **HMAC / signed request** | The secret signs the request payload, so the request cannot be changed in flight. Common in fintech and exchanges (Binance is the standard example). |
| **JWT** | A signed, self-describing token. Often an implementation detail of OAuth rather than a separate choice. |
| **SAML / SSO** | Enterprise single sign-on. Usually a signal that the customer is an organisation, not a developer. |
| **Self-serve** | A developer can sign up, get credentials and make a call without talking to a human or paying. |
| **Trial-then-paid** | Free or trial access exists, but the useful tier is behind a card eventually. Counted as "can start today" in the headline number. |
| **Gated** | Credentials require a paid plan, admin approval, a partner agreement or a sales call. |
| **Partner programme** | A formal application process to become an integration partner. Common in ads and marketplaces. |
| **API surface** | What the docs actually expose: REST endpoints, GraphQL, webhooks, SDKs. |
| **Breadth (small / medium / large)** | A crude label from counting endpoint-shaped strings in the docs: fewer than 20 is small, fewer than 150 is medium, above that is large. |
| **Aggregator** | A site that documents *other* people's APIs: n8n, Zapier, Make, Pipedream, Postman, RapidAPI, apis.guru. Useful to a human, wrong as a source here. |
| **Bot wall** | A 403, a 202 challenge or an empty JavaScript shell instead of the docs. |
| **Cross-check** | Classifying two documentation pages separately and lowering confidence when they disagree. |
| **Confidence** | A simple additive score (docs found, auth found, access found, API found, page agreement). It is not a probability and the page never presents it as one. |
| **In-sample accuracy** | Accuracy measured on the same 15 apps that were used to fix the rules. Honest, and not a held-out estimate. |
| **Cache** | A saved copy of a search response or a fetched page, so a run can be repeated offline and inspected stage by stage. |

---

## System Architecture

```text
                    agent/apps.json  (100 apps)
                            │
                            ▼
   ┌────────────────────────────────────────────────────────────┐
   │ 1. DISCOVER  agent/discover.py                             │
   │    "<app> API authentication documentation" → ranked URLs   │
   │    scores URL shape, vendor domain, title; drops aggregators│
   └────────────────────────────────────────────────────────────┘
                            │  up to 3 doc URLs + the pricing page
                            ▼
   ┌────────────────────────────────────────────────────────────┐
   │ 2. FETCH  agent/fetch.py  (+ browser fallback)              │
   │    HTML → title, meta description, readable text            │
   │    403 / JS-only pages re-read through a real browser       │
   └────────────────────────────────────────────────────────────┘
                            │  text per page
                            ▼
   ┌────────────────────────────────────────────────────────────┐
   │ 3. CLASSIFY  agent/classify.py + agent/research2.py         │
   │    weighted keyword rules, per page, then combined          │
   │    auth · access · API surface · MCP · breadth              │
   └────────────────────────────────────────────────────────────┘
                            │  per-app record
                            ▼
   ┌────────────────────────────────────────────────────────────┐
   │ 4. CROSS-CHECK  agent/pipeline.py                           │
   │    two pages classified independently, disagreement lowers  │
   │    confidence; a second search decides MCP ownership        │
   └────────────────────────────────────────────────────────────┘
                            │
                            ▼
        agent/data/results_final.json  ──►  build_page.py  ──►  index.html
                            │
                            ▼
                  agent/score.py  ×  agent/audit.json  →  accuracy
```

Every stage writes to disk, so a run can be inspected at any point rather than trusted as a black box. The rules are deliberately dumb and readable: a reviewer can open `agent/classify.py` and see exactly why an app was called gated.

### Why the pipeline looks like this

The first version of the agent guessed documentation URLs from the vendor's domain (`/docs`, `/api`, `/developers`). It landed on marketing home pages and read taglines: Salesforce came out "self-serve" and HubSpot "contact sales" because those are sentences on the front page, not facts about the API. It scored 51.1% on the hand-checked sample, with auth at 26.7%. Replacing URL guessing with a search step was the single largest improvement in the whole project.

The second failure was thinner and more interesting: pages that were right but incomplete. Supabase's auth guide is about SSO, not the API key its API actually uses. BigCommerce's access rules live on a trial page, not in the API docs. Reading three pages and the pricing page, then cross-checking two of them, fixed those.

---

## The code, file by file

### `agent/discover.py` — which URLs are worth reading

Input is a cached web-search response per app (`data/search_cache.json`), so a run is reproducible offline. Each hit is scored:

```python
if any(h in url for h in DOC_HINTS): s += 3      # docs., developer., api., platform.
if any(h in url for h in PATH_HINTS): s += 3     # /docs, /api, /reference, /rest, /graphql
if any(t in url for t in toks): s += 2           # the vendor's own name or domain
if any(k in title for k in ("api","documentation","docs","developer","reference")): s += 2
if "authentication" in url or "auth" in title: s += 2
s += max(0, 3 - (r.get("rank") or 5) * 0.5)      # search rank still counts, but less
```

Aggregators, blogs, code hosts and Q&A sites are excluded by domain before scoring: n8n, Zapier, Make, Pipedream, Postman, RapidAPI, GitHub, npm, Medium, Stack Overflow. That exclusion is not cosmetic; before it the Gumroad row cited n8n's credential docs instead of Gumroad's own API page. The function returns the top three distinct URLs.

`vendor_tokens()` is what keeps the vendor check honest: it strips bracketed notes from the app name (`Twenty (open-source CRM)` → `twenty`), keeps tokens longer than two characters, and adds the first label of the `hint` domain, so `attio.com` also matches a page on `docs.attio.com`.

### `agent/fetch.py` — HTML to text

```python
def clean(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript", "svg"]):
        t.decompose()
    title = (soup.title.get_text(strip=True) if soup.title else "")[:200]
    ...
    text = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True))
```

Three decisions in seven lines. Scripts and styles are removed before reading text, or every page would be classified on its analytics tags. The meta description is kept separately because it is the vendor's own one-line answer to "what does this do", which is what the `what` column needs. Blank lines are collapsed so the text does not bloat the cache files.

`get()` sends a normal desktop user agent, a 12-second timeout, and follows redirects; any exception becomes `status: 0` with the exception name, which the caller treats as "no page" rather than crashing a 100-app run.

### `agent/classify.py` — the rules

Four groups of patterns, all plain regular expressions:

```python
AUTH_RULES = [
    ("OAuth 2.0", [r"oauth\s*2", r"\boauth\b"]),
    ("API key", [r"api[-\s]?key", r"api[-\s]?token", r"secret[-\s]?key"]),
    ("Basic auth", [r"basic auth"]),
    ("Bearer token", [r"bearer"]),
    ("Personal access token", [r"personal access token", r"personal api token"]),
    ("JWT", [r"\bjwt\b"]),
    ("HMAC / signed request", [r"\bhmac\b", r"request signature"]),
    ("SAML / SSO", [r"\bsaml\b", r"\bsso\b"]),
    ("API key", [r"api_id", r"api_hash", r"bot token", r"\bx-api-key\b"]),
]
```

`score_auth()` weights a page twice when its URL or title says auth, accumulates hits per label, keeps labels scoring 2 or more, and falls back to the single strongest label if nothing reaches the threshold. It returns at most three labels plus the URL that justified each one, which is what makes the table clickable evidence instead of an opinion.

Access is a tug-of-war between two lists, not a single phrase match:

```python
SELF_SERVE = [r"free (tier|plan|forever|account|sandbox)", r"get (your|an) api key", ...]
TRIAL      = [r"\btrial\b", r"14[-\s]day", r"sandbox", ...]
GATED      = [r"contact sales", r"partner (program|agreement)", r"enterprise (plan|tier|only)", ...]
STRONG_GATED = [r"requires? (explicit )?approval", r"subject to approval", r"must be approved", ...]
```

```python
if ss >= 2 and ga <= ss:            g = "self-serve"
elif ss >= 1 and ga > ss:           g = "trial-then-paid"
elif tr >= 2 and ga <= tr:          g = "trial-then-paid"
elif ga >= 2:                       g = "partner-or-contact-sales"
elif ss or tr:                      g = "self-serve"
else:                               g = "unknown"
```

The two-tier gating lists exist because of a specific bug: Pipedrive was marked gated because the phrase "Partner Program" appears in its navigation menu. `STRONG_GATED` requires approval *language* ("requires explicit approval", "subject to approval") rather than the bare phrase, and a single strong hit overrides everything else in `pipeline.py`.

API surface is a count, not a judgement:

```python
ENDPOINT = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+[/\"`]|/v\d+/[a-z]", re.I)
breadth = "small" if n < 20 else ("medium" if n < 150 else "large")
```

Counting `GET /v1/...` shapes is a proxy for "how much API is there". It is crude, it is stated as crude in the limits, and it is enough to separate a two-endpoint integration from a platform.

`verdict()` then turns the three fields into the answer the brief actually asks for:

```python
if not have_docs:                          return "blocked", "no public documentation found by the agent"
if not api["styles"]:                      return "blocked", "no documented public API surface found"
if gating == "partner-or-contact-sales":   return "gated",   "credentials need a paid plan, partnership or admin approval"
if gating == "unknown":                    return "unclear", "auth and access documented but no public self-serve path found"
return "buildable", ""
```

### `agent/research2.py` — per-page classification and the cross-check

This is pass 2's brain, and it differs from `classify.py` in two ways that mattered.

**Auth is combined across pages, with a second route to a label.** A label survives if its weighted score is 2 or more *or* it appears on at least two pages. That is how Supabase's key was found: the API key was mentioned once on the main docs page and once on a linked reference page, and neither page alone said "auth".

**The pricing page counts double for gating.** Access is a commercial fact, and the commercial fact lives on the pricing page, not the docs:

```python
if pricing_text:
    ss += classify.hits(pricing_text, classify.SELF_SERVE)
    tr += classify.hits(pricing_text, classify.TRIAL)
    ga += 2 * classify.hits(pricing_text, classify.GATED)
```

**Agreement is recorded, not hidden.** `research_v2` compares the access label from page 1 and page 2, and the top auth label from each, and returns `agreement` between 0 and 1. Disagreement does not get resolved by picking one; it lowers confidence and the row keeps both.

### `agent/pipeline.py` — the run, and the overrides

`run(app)` assembles one record. It reads up to three documentation pages (`d0`, `d1`, `d2`), the pricing page, and — if no page came back over HTTP — the browser copy in `data/browser/`. Then it applies the overrides that the pass-3 fixes added, in order:

```python
if strong >= 1:                                   gate = "partner-or-contact-sales"
elif hits(pricing_text, SELF_SERVE) >= 2 and hits(pricing_text, GATED) <= 2: gate = "self-serve"
elif ss_docs >= 2 and ga_docs <= 1:               gate = "self-serve"
elif ss_docs >= 1 and hits(pricing_text, GATED) >= 1: gate = "trial-then-paid"
elif ga_docs >= 2 and ss_docs == 0:               gate = "partner-or-contact-sales"
elif hits(pricing_text, SELF_SERVE + TRIAL) >= 2 and ga_docs == 0: gate = "trial-then-paid"
```

That ordering is the whole pass-3 improvement in one block: explicit approval language beats everything, a pricing page that says "free" twice beats a docs page that mentions "contact sales" once, and a docs page that says "get your API key" beats a pricing page that mentions an enterprise tier.

Confidence is additive and capped:

```python
conf = 0.3
conf += 0.25 if docs else (0.1 if highlights else 0)
conf += 0.2  if auth else 0
conf += 0.15 if gate != "unknown" else 0
conf += 0.1  if api["styles"] else 0
conf += 0.1 * rec["agreement"]        # only when two pages were compared
rec["confidence"] = round(min(conf, 0.97), 2)
```

It never reaches 1.0, on purpose: this is a keyword pipeline reading marketing pages, and a 0.97 ceiling is a more honest statement than certainty.

**MCP ownership is a separate question with its own search**, because "does an MCP server exist" is not answerable from an API docs page:

```python
MCP_DIRS = ("smithery.ai", "mcp.so", "glama.ai", "mcpservers.org", "mcpmarket.com",
            "composio.dev", "github.com", "modelcontextprotocol.io", "pulsemcp.com", "mcp-server")

exact    = bool(dom) and (host == dom or host.endswith("." + dom))
docshost = host.startswith(("docs.", "developer.", "developers.", "mcp.", "api.")) and any(t in host for t in toks)
if exact or docshost or alias:  return "official", url
if any(d in host for d in MCP_DIRS) and any(t in (title + url).lower() for t in toks):
    return "community", url
```

`vendor_hosts_for()` first collects the hosts that the docs search itself showed to be the vendor's, which is what stops a vendor with an unusual domain from being called community.

### `agent/run2.py` — the crawl

Eight threads, one app each, and every page cached to disk the first time it is fetched:

```python
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(one, a, cache) for a in apps]
```

Eight is a politeness setting as much as a speed one: it keeps a 100-app run to roughly four minutes without hammering any single vendor. A failure inside one app is caught and recorded as `{"n": i, "error": ...}` so a single bad page cannot end the run. Pages shorter than 400 characters are treated as empty, because a bot wall or a cookie notice is not documentation.

### `agent/score.py` — the only number that is not self-reported

```python
BIN = {"self-serve": "self-serve", "trial-then-paid": "self-serve",
       "partner-or-contact-sales": "gated", "unknown": "unknown"}

auth_ok   = bool(pred_auth & set(a["auth"]))            # any overlap counts
access_ok = norm_access(r.get("gating")) == a["access"]
mcp_pred  = r.get("api", {}).get("mcp")          # "official" | "community" | "none"
mcp_any   = bool(mcp_pred) and mcp_pred != "none"  # the hand check recorded yes/no
mcp_ok    = mcp_any == a["mcp"]
acc = round(sum(1 for r in rows for f in fields if r[f]) / (len(rows) * 3) * 100, 1)
```

Three field-level checks per audited app, 45 judgements in total. Auth is scored as set overlap because a vendor can legitimately document two methods; access is scored after collapsing the agent's four labels into the human's two; MCP is scored as presence versus absence, because the hand check recorded "has an MCP server, yes/no".

### `build_page.py` — the case study

A single script that reads `results_final.json`, `accuracy.json` and `audit.json` and writes `index.html` (and a copy at `site/index.html`). The page is generated, not hand-written: change a result and the table changes. That is why the numbers on the page and the numbers in this README come from the same files.

---

## Skills this repo demonstrates

**Languages**
- Python 3.10+ for the whole pipeline: discovery, fetching, classification, scoring and page generation
- JSON as the data layer: the 100-app input, per-page caches, per-app results and the hand-filled audit
- HTML and CSS produced by `build_page.py` template strings for the case-study page

**Frameworks and libraries**
- `requests` for HTTP, BeautifulSoup (`bs4`) for HTML to text
- `concurrent.futures.ThreadPoolExecutor` for the eight-worker crawl
- `re` for the classification rules, `json`/`os`/`pathlib` for the on-disk cache and result files
- A real browser as the fallback for pages that refuse plain HTTP

**APIs and services**
- Web search results per app (cached, so a run is reproducible offline)
- Vendor documentation pages and pricing pages over HTTP
- A browser fallback for 403s, 202 challenges and JavaScript-only shells
- GitHub Pages for the published case study

**Concepts a reader can take away**
- Search-based URL discovery and ranking instead of guessing `/docs` paths, and why that was the single largest accuracy improvement
- Transparent, auditable classification: weighted keyword rules a reviewer can read and disagree with
- Cross-checking two pages and lowering confidence when they disagree
- Measuring accuracy against a hand-filled audit file rather than self-grading, and stating plainly that the sample is in-sample
- Cache-based reproducibility: every stage writes to disk so a run can be inspected at any point
- Reporting "no public documentation" as a legitimate finding instead of inventing an answer

## Setup

Python 3.10+ with two libraries. No API keys, no accounts, no paid services.

```bash
git clone https://github.com/Gunjannnn30/composio-app-research.git
cd composio-app-research
pip install requests beautifulsoup4
```

## Usage

Rebuild the results from the committed inputs and render the page:

```bash
cd agent
python3 pipeline.py     # data/results_final.json
python3 score.py        # accuracy against audit.json -> data/accuracy.json
cd ..
python3 build_page.py   # index.html + site/index.html
```

Re-crawl the web (only needed when the caches are stale, roughly 4 minutes for 100 apps):

```bash
cd agent && python3 run2.py
```

Point it at a different list: replace `agent/apps.json`, delete `agent/data/search_cache.json`, `agent/data/mcp_cache.json` and `agent/data/pages2/`, then run `run2.py`, `pipeline.py`, `score.py`, `build_page.py`.

### What is committed and what is not

| Path | Committed | Why |
| :--- | :--- | :--- |
| `agent/data/results_*.json`, `accuracy.json`, `audit.json` | yes | the answers and the evidence trail |
| `agent/data/search_cache.json`, `mcp_cache.json` | no | vendor docs pages contain example API keys and bot tokens; GitHub push protection refuses them (correctly) |
| `agent/data/pages2/`, `browser/`, `home/` | no | same reason, and they are large |
| `index.html`, `site/index.html` | yes | the deliverable itself |

The caches are inputs, not results. `run2.py` rebuilds them; the committed results were produced from exactly those queries, which are listed in `agent/discover.py`.

---

## Accuracy and Verification

15 apps were sampled across all 10 categories (every sixth app). For each one the documentation page the agent cited was opened and read by hand, plus the vendor pricing page where access was in question. Three fields per app: primary auth method, access (self-serve vs gated), MCP.

| Pass | What changed | Accuracy | Auth | Access | MCP |
| :--- | :--- | ---: | ---: | ---: | ---: |
| 1 | guessed docs URLs, one page, loose keywords | **51.1%** | 26.7% | 60.0% | 66.7% |
| 2 | search-discovered docs, pricing pages, cross-check | **91.1%** | 86.7% | 86.7% | 100% |
| 3 | browser fallback, MCP search, rules fixed from the misses | **100%** | 100% | 100% | 100% |

**The 100% is in-sample and the page says so.** The same 15 apps were used to fix the rules, so a held-out sample would score lower. What the number is good for is the direction and the specific failure modes it closed:

- Pipedrive was marked gated because the phrase "Partner Program" appears in its navigation. Fixed by requiring approval language ("requires explicit approval", "subject to approval") rather than the bare phrase.
- Telegram scored no auth at all: it authenticates with `api_id` / `api_hash` and bot tokens, which were not in the pattern list.
- Supabase's auth page is about SSO, so the API key its API actually uses was missed until a third page was read.
- Gumroad's evidence link pointed at a third-party aggregator and was replaced with `gumroad.com/api`. This is the one row carrying a human correction, marked ✎ in the table.

### How the sample was chosen

Every sixth app in the list: 3, 8, 13, 18 … 98. That gives 15 apps and lands at least one in every category without cherry-picking by difficulty. Each audit entry records the app, the human's auth answer, the human's access answer, whether an MCP server exists, and the URL that was read to decide:

```json
{ "n": 3, "app": "Pipedrive", "auth": ["OAuth 2.0"], "access": "self-serve", "mcp": true,
  "checked": "https://developers.pipedrive.com/docs/api/v1/Oauth" }
```

---

## Known Limits

- **Three apps ended with no captured documentation page at all**: WhatsApp Business, Meta Ads and Brex. Nine more pages came through a real browser because plain HTTP was refused or returned an empty shell (Salesforce and Salesforce Commerce Cloud sit behind a Cloudflare 403, Binance answers with a 202 challenge, Airtable, Lark, QuickBooks and Xero are JS-only shells, and Threads and iPayX only resolved in a browser). For those the honest finding is "no public docs the agent could read", which the brief explicitly allows as an answer.
- **The keyword rules read text, they do not understand it.** A docs page that mentions OAuth in a changelog will register OAuth. The cross-check catches some of this, not all.
- **"What it does" is the vendor's own meta description**, so a few rows read like marketing copy. It was left as-is rather than rewritten by hand, because rewriting it would be a human answer presented as the agent's.
- **MCP ownership is decided by domain.** A vendor's MCP on a docs subdomain counts as official; a genuinely official server living on a third-party host would be called community.
- **Breadth labels are crude**: endpoint-pattern counts, not a real inventory of the API.
- **`unclear` is not the same as `gated`.** 17 rows say the docs describe auth but never show a public path to credentials. Some of those vendors do have a path the agent did not find; the label is a statement about the documentation, not about the company.
- **The 100% is in-sample.** A fresh sample of 15 apps would score lower, and the page says so in the same font size as the number.

---

## Frequently asked questions

### Why use rules instead of an LLM to classify each page?

Three reasons. First, auditability: a reviewer can read `classify.py` and disagree with a specific pattern, which is not possible with a model's opinion. Second, reproducibility: the same inputs give the same outputs, so the accuracy table means something. Third, honesty: an LLM would have produced a confident answer for the apps whose documentation could not be read, and the whole point of the exercise is that "no public docs" is a legitimate finding.

### Then what is the agent part?

The agent is the loop: it searches for each app's docs, ranks the results, fetches pages, falls back to a real browser when HTTP is refused, classifies each page, cross-checks two of them, searches again for an MCP server, and writes a record with evidence. The rules are the judgement inside it; the agent is what makes 100 apps × 4 fields feasible in four minutes instead of a week.

### Is 100% accuracy believable?

Not as a claim about the general case, and the README does not make it as one. It is 45 hand-checked judgements on the same 15 apps that were used to fix the rules, so it measures "did I close the failure modes I found", not "will this be right on the next 100 apps". The honest read is the direction: 51% → 91% → 100%, with auth going from 27% to 100% because the two real bugs (Telegram's `api_id`, Supabase's SSO page) were found and fixed.

### How do you know the hand check itself is right?

You do not, fully. What the audit does record is the URL that was read for each judgement, so anyone can re-check a row in the time it takes to open one page. The audit was filled in by reading the cited page, not by reading the agent's output and agreeing with it.

### Why does the pricing page count double for access?

Because access is a commercial fact and the pricing page is where a vendor states it. A docs page saying "contact sales" is often a leftover sentence from a template; a pricing page that says "Free: 1,000 requests" is a commitment. Weighting the pricing page twice is a blunt version of that, and it moved access accuracy from 60% to 86.7%.

### What counts as "buildable"?

Docs found, an API surface described, and a public self-serve or trial path to credentials. A vendor with a beautiful API and a partner-only onboarding is `gated`, not buildable, because the first question an integration team asks is "can I get a key today". 62 apps pass.

### Why is `unknown` a separate label from `gated`?

Because they are different failures. `gated` means the docs say access needs money or approval. `unknown` means the docs describe auth but never state how to obtain credentials, which is usually a documentation gap rather than a policy. Collapsing them would hide 17 rows of "the docs do not say", which is itself a finding about developer experience.

### Why is MCP ownership decided by domain?

Because there is no other machine-checkable signal. A vendor's server on `docs.vendor.com/mcp` is official; a server on Smithery is community even if the vendor wrote it. The rule can be wrong at the edges, and it is stated as a limit rather than hidden. The alternative — reading each server's repository — is 90 separate judgements, which is a different project.

### Why are some caches not committed?

Vendor documentation pages contain example API keys, bot tokens and private keys. GitHub push protection blocks them, correctly. The caches are inputs, not results: `run2.py` rebuilds them from the queries in `discover.py`, and the committed results were produced from exactly those queries.

### How long does a full run take?

About four minutes for 100 apps on eight threads, plus the browser fallbacks, which are slower because each is a real page load. Rebuilding the results from committed caches (no network) takes seconds.

### What would you do with another week?

Three things, in order. A held-out sample of 15 different apps, so the accuracy number is an estimate rather than a fit. A real inventory of API breadth from OpenAPI documents where a vendor publishes one, instead of counting endpoint-shaped strings. And a "why this is gated" sentence per gated row, pulled from the pricing page, because "contact sales" and "admin approval" are very different blockers for a platform team.

### How would this scale to 1,000 apps?

The pipeline is already per-app and cached, so the constraint is politeness and time, not code: 1,000 apps is roughly 40 minutes at the same concurrency, or it runs in batches overnight. The part that would not scale is the hand check — a 10% sample is 100 apps, so the audit would need to be spread across categories and weighted by how surprising the answer is.

### Why is the one-line "what it does" the vendor's own copy?

Because rewriting it by hand would mix a human's answer into a column the agent produced, and the brief's point is that the agent did the work. The cost is that a few rows read like marketing. A better fix than hand-editing would be a second pass that summarises the description with a small local model, with the summary labelled as generated.

### Why 100 apps in 10 fixed categories?

Because the brief specified exactly that, and because a fixed, published list is what makes the run reproducible. Anyone can take `apps.json`, re-run the pipeline, and compare their output with the committed results row by row.

### What is the confidence number actually for?

Sorting and review, not decision-making. Rows below 0.6 are the ones worth reading first, because they are the ones where the pipeline found little: no docs, no auth label, or two pages that disagreed. It is not a probability and the page does not call it one.

---

## Repository Layout

```text
agent/apps.json          the 100 apps (input)
agent/discover.py        search results -> documentation URLs
agent/fetch.py           HTTP -> title, description, text
agent/classify.py        the rules
agent/research2.py       multi-page classification, cross-check
agent/run2.py            crawl pass
agent/pipeline.py        the agent end to end
agent/score.py           accuracy vs the hand check
agent/audit.json         the 15 hand-checked apps
agent/data/              results, accuracy, audit output
build_page.py            renders the case study
index.html               the deliverable (GitHub Pages)
site/index.html          same file, kept for local preview
scripts/deploy.sh        push helper used during the build
```

## Notes

The research was done with AI tooling, which the brief allows and expects. Everything in the pipeline is explainable line by line, and the numbers on the page come from `score.py` running against a file a human filled in by reading documentation, not from the agent grading itself.
