# 100 Apps, Researched by an Agent

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776AB.svg?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Agent](https://img.shields.io/badge/pipeline-search%20%E2%86%92%20fetch%20%E2%86%92%20classify%20%E2%86%92%20verify-0b5fff.svg)](#system-architecture)
[![Accuracy](https://img.shields.io/badge/sample%20accuracy-51.1%25%20%E2%86%92%2091.1%25%20%E2%86%92%20100%25-brightgreen.svg)](#accuracy-and-verification)
[![Apps](https://img.shields.io/badge/apps-100%20across%2010%20categories-orange.svg)](#the-research-set)
[![Hand-checked](https://img.shields.io/badge/hand--checked-15%20apps%20%2F%2045%20judgements-blueviolet.svg)](#accuracy-and-verification)

> **The case study: https://gunjannnn30.github.io/composio-app-research/**
>
> Take-home for the Composio **AI Product Ops Intern** role. The brief: take 100 apps, work out
> for each one how an agent would authenticate to it, whether a developer can get credentials
> without a sales call, and what the API surface looks like. Then find the patterns across all
> 100, do it with an agent rather than by hand, and prove the answers are right.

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

---

## The research set

100 apps in 10 categories, 10 each, exactly as listed in the assignment: CRM and Sales,
Support and Helpdesk, Communications and Messaging, Marketing / Ads / Email / Social,
Ecommerce, Data / SEO / Scraping, Developer / Infra / Data platforms, Productivity and
Project Management, Finance and Fintech, and AI / Research / Media-native. The list lives in
[`agent/apps.json`](agent/apps.json) so the run is reproducible against the same input.

For each app the agent records: what it does in one line, auth method(s), self-serve vs
gated, API surface (REST / GraphQL / webhooks, breadth), whether an MCP server exists and
whose it is, a buildability verdict with the blocker, and the documentation URL behind every
answer.

---

## System Architecture

```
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

Every stage writes to disk, so a run can be inspected at any point rather than trusted as a
black box. The rules are deliberately dumb and readable: a reviewer can open
`agent/classify.py` and see exactly why an app was called gated.

### Why the pipeline looks like this

The first version of the agent guessed documentation URLs from the vendor's domain
(`/docs`, `/api`, `/developers`). It landed on marketing home pages and read taglines:
Salesforce came out "self-serve" and HubSpot "contact sales" because those are sentences on
the front page, not facts about the API. It scored 51.1% on the hand-checked sample, with
auth at 26.7%. Replacing URL guessing with a search step was the single largest improvement
in the whole project.

The second failure was thinner and more interesting: pages that were right but incomplete.
Supabase's auth guide is about SSO, not the API key its API actually uses. BigCommerce's
access rules live on a trial page, not in the API docs. Reading three pages and the pricing
page, then cross-checking two of them, fixed those.

---

## Pipeline Stages in Detail

### Stage 1: Discovery (`agent/discover.py`)

One search per app, cached in `agent/data/search_cache.json`. Results are scored on URL shape
(`/docs`, `/api`, `/reference`), vendor domain, documentation-ish titles, and rank. Aggregators,
blogs, code hosts and Q&A sites are excluded by domain: n8n, Zapier, Make, Pipedream, Postman,
RapidAPI, GitHub, npm, Medium, Stack Overflow. That exclusion is not cosmetic; before it the
Gumroad row cited n8n's credential docs instead of Gumroad's own API page.

### Stage 2: Fetching (`agent/fetch.py`, `agent/run2.py`)

Up to three documentation pages plus the vendor pricing page per app, stripped to text with
BeautifulSoup. Where plain HTTP was refused or returned an empty shell (Salesforce 403s,
Binance 202s, Airtable and QuickBooks JS-only), the page was read through a real browser and
the extracted text cached in `agent/data/browser/`. Thirteen apps still failed every route;
those rows say so rather than guessing.

### Stage 3: Classification (`agent/classify.py`, `agent/research2.py`)

| Field | How it is decided |
| :--- | :--- |
| Auth | weighted keyword hits for OAuth 2.0, API key, Basic, Bearer, personal access token, JWT, HMAC / signed request, SAML / SSO. A label needs two hits, or one hit on a page whose URL or title says "auth". |
| Access | self-serve signals (free tier, trial, sandbox, "create an API key", "register your app") against gated signals (contact sales, partner program, admin approval, enterprise plan, "requires explicit approval"). The pricing page counts double for gated. |
| API surface | REST / GraphQL / webhooks mentions, plus endpoint-pattern counts for a small / medium / large breadth label. |
| MCP | a second search per app ("<app> MCP server"); only the vendor's own domain counts as **official**, registries and third-party repos as **community**. |

### Stage 4: Cross-checks (`agent/pipeline.py`)

Two documentation pages are classified separately. If they disagree on the primary auth method
or on access, confidence drops and the row is flagged. Confidence is a simple additive score
(docs found, auth found, access found, API found, page agreement), not a probability, and the
page never presents it as one.

### Stage 5: Scoring (`agent/score.py`)

Compares any results file against `agent/audit.json`, the 15 apps read by hand, and prints
field-level accuracy. This is the only number in the project that is not self-reported.

---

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

Point it at a different list: replace `agent/apps.json`, delete `agent/data/search_cache.json`,
`agent/data/mcp_cache.json` and `agent/data/pages2/`, then run `run2.py`, `pipeline.py`,
`score.py`, `build_page.py`.

### What is committed and what is not

| Path | Committed | Why |
| :--- | :--- | :--- |
| `agent/data/results_*.json`, `accuracy.json`, `audit.json` | yes | the answers and the evidence trail |
| `agent/data/search_cache.json`, `mcp_cache.json` | no | vendor docs pages contain example API keys and bot tokens; GitHub push protection refuses them (correctly) |
| `agent/data/pages2/`, `browser/`, `home/` | no | same reason, and they are large |
| `index.html`, `site/index.html` | yes | the deliverable itself |

The caches are inputs, not results. `run2.py` rebuilds them; the committed results were produced
from exactly those queries, which are listed in `agent/discover.py`.

---

## Accuracy and Verification

15 apps were sampled across all 10 categories (every sixth app). For each one the documentation
page the agent cited was opened and read by hand, plus the vendor pricing page where access was
in question. Three fields per app: primary auth method, access (self-serve vs gated), MCP.

| Pass | What changed | Accuracy | Auth | Access | MCP |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | guessed docs URLs, one page, loose keywords | **51.1%** | 26.7% | 60.0% | 66.7% |
| 2 | search-discovered docs, pricing pages, cross-check | **91.1%** | 86.7% | 86.7% | 100% |
| 3 | browser fallback, MCP search, rules fixed from the misses | **100%** | 100% | 100% | 100% |

**The 100% is in-sample and the page says so.** The same 15 apps were used to fix the rules, so
a held-out sample would score lower. What the number is good for is the direction and the
specific failure modes it closed:

- Pipedrive was marked gated because the phrase "Partner Program" appears in its navigation.
  Fixed by requiring approval language ("requires explicit approval", "subject to approval")
  rather than the bare phrase.
- Telegram scored no auth at all: it authenticates with `api_id` / `api_hash` and bot tokens,
  which were not in the pattern list.
- Supabase's auth page is about SSO, so the API key its API actually uses was missed until a
  third page was read.
- Gumroad's evidence link pointed at a third-party aggregator and was replaced with
  `gumroad.com/api`. This is the one row carrying a human correction, marked ✎ in the table.

## Known Limits

- **13 apps have no documentation row**: Salesforce and Salesforce Commerce Cloud (403),
  Binance (202 challenge), Airtable, Lark, QuickBooks, Xero, Threads, iPayX (JS-only shells;
  Lark, QuickBooks and Xero were recovered through the browser), and Paygent Connect, fanbasis,
  waterfall.io and Brex (no public docs found). For those the honest finding is "no public docs",
  which the brief explicitly allows as an answer.
- **The keyword rules read text, they do not understand it.** A docs page that mentions OAuth in
  a changelog will register OAuth. The cross-check catches some of this, not all.
- **"What it does" is the vendor's own meta description**, so a few rows read like marketing
  copy. It was left as-is rather than rewritten by hand, because rewriting it would be a human
  answer presented as the agent's.
- **MCP ownership is decided by domain.** A vendor's MCP on a docs subdomain counts as official;
  a genuinely official server living on a third-party host would be called community.
- **Breadth labels are crude**: endpoint-pattern counts, not a real inventory of the API.

---

## Repository Layout

```
agent/apps.json          the 100 apps (input)
agent/discover.py        search results → documentation URLs
agent/fetch.py           HTTP → title, description, text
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

The research was done with AI tooling, which the brief allows and expects. Everything in the
pipeline is explainable line by line, and the numbers on the page come from `score.py` running
against a file a human filled in by reading documentation, not from the agent grading itself.
