"""Render the single-page case study from data/results_verified.json."""
import json, collections, html, datetime

D = "agent/data"
rows = json.load(open(f"{D}/results_verified.json"))
acc = json.load(open(f"{D}/accuracy.json"))
audit = json.load(open("agent/audit.json"))

BIN = {"self-serve": "self-serve", "trial-then-paid": "self-serve",
       "partner-or-contact-sales": "gated", "unknown": "unclear"}

def esc(s):
    return html.escape(str(s or ""))

def access_bin(r):
    return BIN.get(r["gating"], "unclear")

# ---------- patterns ----------
auth_counts = collections.Counter()
for r in rows:
    for a in r["auth"]:
        auth_counts[a] += 1
n = len(rows)
access_counts = collections.Counter(access_bin(r) for r in rows)
mcp_counts = collections.Counter(r["api"]["mcp"] for r in rows)
verdict_counts = collections.Counter(r["verdict"] for r in rows)

by_cat = collections.defaultdict(lambda: {"n": 0, "self": 0, "gated": 0, "unclear": 0, "mcp": 0})
KEY = {"self-serve": "self", "gated": "gated", "unclear": "unclear"}
for r in rows:
    c = by_cat[r["category"]]
    c["n"] += 1
    c[KEY[access_bin(r)]] += 1
    if r["api"]["mcp"] != "none":
        c["mcp"] += 1

oauth = sum(1 for r in rows if "OAuth 2.0" in r["auth"])
apikey = sum(1 for r in rows if "API key" in r["auth"])
both = sum(1 for r in rows if "OAuth 2.0" in r["auth"] and "API key" in r["auth"])
browser_rows = sum(1 for r in rows if r.get("source") == "browser+search")
neither = sum(1 for r in rows if not r["auth"])
official_mcp = mcp_counts.get("official", 0)
any_mcp = official_mcp + mcp_counts.get("community", 0)

# gated by category, worst first
gated_cats = sorted([(k, v) for k, v in by_cat.items() if v["n"] >= 5],
                    key=lambda kv: -(kv[1]["gated"] / kv[1]["n"]))[:4]
# easiest categories
easy_cats = sorted([(k, v) for k, v in by_cat.items() if v["n"] >= 5],
                   key=lambda kv: -(kv[1]["self"] / kv[1]["n"]))[:4]

def pct(a, b):
    return f"{round(a / b * 100)}%"

# ---------- table ----------
cats = []
for r in rows:
    if r["category"] not in cats:
        cats.append(r["category"])

def badge(txt, cls):
    return f'<span class="b {cls}">{esc(txt)}</span>'

def auth_cell(r):
    if not r["auth"]:
        return badge("not documented", "warn")
    return " ".join(badge(a, "auth") for a in r["auth"][:2])

def access_cell(r):
    b = access_bin(r)
    label = {"self-serve": "self-serve", "gated": "gated", "unclear": "unclear"}[b]
    cls = {"self-serve": "ok", "gated": "no", "unclear": "warn"}[b]
    extra = ""
    if r["gating"] == "trial-then-paid":
        extra = '<span class="sub">trial then paid</span>'
    if b == "gated":
        extra = '<span class="sub">paid plan / partner</span>'
    return badge(label, cls) + extra

def mcp_cell(r):
    m = r["api"]["mcp"]
    if m == "official":
        return badge("official", "ok")
    if m == "community":
        return badge("community", "mid")
    return '<span class="dim">none found</span>'

def api_cell(r):
    s = r["api"]["styles"]
    if not s:
        return '<span class="dim">no public API found</span>'
    return " ".join(badge(x, "api") for x in s[:3]) + f'<span class="sub">{r["api"]["breadth"]}</span>'

table_rows = []
for c in cats:
    table_rows.append(f'<tr class="cat"><td colspan="8">{esc(c)}</td></tr>')
    for r in [x for x in rows if x["category"] == c]:
        ev = r["evidence"][0] if r["evidence"] else ""
        ev_html = f'<a href="{esc(ev)}" target="_blank" rel="noopener">docs</a>' if ev else '<span class="dim">none</span>'
        mcp_ev = r["api"].get("mcp_evidence")
        if mcp_ev and r["api"]["mcp"] != "none":
            ev_html += f' · <a href="{esc(mcp_ev)}" target="_blank" rel="noopener">mcp</a>'
        fix = ' <span class="fix" title="human-corrected">✎</span>' if r.get("human_fix") else ""
        table_rows.append(
            f'<tr><td class="num">{r["n"]}</td><td class="app">{esc(r["app"])}{fix}</td>'
            f'<td class="what">{esc(r["what"][:150])}</td>'
            f'<td>{auth_cell(r)}</td><td>{access_cell(r)}</td><td>{api_cell(r)}</td>'
            f'<td>{mcp_cell(r)}</td><td class="ev">{ev_html}</td></tr>')

# ---------- verification table ----------
p3 = {r["n"]: r for r in acc["pass3"]["rows"]}
p1 = {r["n"]: r for r in acc["pass1"]["rows"]}
ver_rows = []
for a in audit["apps"]:
    r3, r1 = p3[a["n"]], p1[a["n"]]
    def mark(ok):
        return '<span class="ok-mark">hit</span>' if ok else '<span class="miss-mark">miss</span>'
    pred = ", ".join(r3["pred_auth"]) or "nothing"
    ver_rows.append(
        f'<tr><td>{esc(a["app"])}</td><td class="mono">{esc(", ".join(a["auth"]))}</td>'
        f'<td class="mono">{esc(pred)}</td><td>{mark(r3["auth_ok"])}</td>'
        f'<td>{esc(a["access"])}</td><td>{mark(r3["access_ok"])}</td>'
        f'<td>{"yes" if a["mcp"] else "no"}</td><td>{mark(r3["mcp_ok"])}</td>'
        f'<td>{"hit" if (r1["auth_ok"] and r1["access_ok"] and r1["mcp_ok"]) else "miss"}</td></tr>')

no_docs = [r["app"] for r in rows if not r["docs_url"]]

html_doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Composio AI Product Ops take-home - 100 apps, researched by an agent</title>
<style>
:root{{--ink:#101418;--muted:#5b6672;--line:#e3e7ec;--bg:#fbfcfd;--accent:#0b5fff;--ok:#0f7b3f;--okbg:#e7f5ec;--no:#a02020;--nobg:#fbeaea;--warn:#8a5a00;--warnbg:#fdf3dd;--mid:#3c5a9a;--midbg:#eaf0fb}}
*{{box-sizing:border-box}}
body{{margin:0;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif;color:var(--ink);background:var(--bg)}}
.wrap{{max-width:1180px;margin:0 auto;padding:28px 22px 60px}}
header{{border-bottom:1px solid var(--line);padding-bottom:18px;margin-bottom:26px}}
.kicker{{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:600}}
h1{{font-size:31px;line-height:1.15;margin:8px 0 10px;letter-spacing:-.02em}}
.lede{{font-size:16px;color:#2b333b;max-width:820px;margin:0}}
.meta{{margin-top:14px;font-size:13px;color:var(--muted);display:flex;gap:18px;flex-wrap:wrap}}
h2{{font-size:20px;margin:38px 0 12px;letter-spacing:-.01em}}
h2 .n{{color:var(--muted);font-weight:500;margin-right:8px}}
h3{{font-size:15px;margin:22px 0 8px}}
p{{margin:0 0 12px;max-width:900px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:16px 0 6px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px}}
.big{{font-size:27px;font-weight:700;letter-spacing:-.02em;display:block;line-height:1.1}}
.card .lab{{font-size:12.5px;color:var(--muted);margin-top:5px;display:block}}
.patterns{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:6px 18px 14px;margin-top:10px}}
.patterns ol{{margin:0;padding-left:20px}}
.patterns li{{margin:11px 0;padding-left:2px}}
.patterns b{{font-weight:650}}
.b{{display:inline-block;font-size:11.5px;line-height:1.6;padding:1px 7px;border-radius:99px;font-weight:600;white-space:nowrap}}
.b.ok{{color:var(--ok);background:var(--okbg)}} .b.no{{color:var(--no);background:var(--nobg)}}
.b.warn{{color:var(--warn);background:var(--warnbg)}} .b.mid{{color:var(--mid);background:var(--midbg)}}
.b.auth,.b.api{{color:#2f3a45;background:#eef1f5}}
.sub{{font-size:11px;color:var(--muted);margin-left:5px}}
.dim{{color:#9aa4ae;font-size:12.5px}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden;font-size:13px}}
th{{text-align:left;font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);background:#f6f8fa;padding:9px 10px;border-bottom:1px solid var(--line);position:sticky;top:0}}
td{{padding:9px 10px;border-bottom:1px solid #eef1f4;vertical-align:top}}
tr.cat td{{background:#f0f3f7;font-weight:650;font-size:12px;letter-spacing:.03em;color:#2b333b}}
td.num{{color:var(--muted);width:34px}} td.app{{font-weight:600;white-space:nowrap}} td.what{{color:#39424c;max-width:300px}}
td.ev a{{color:var(--accent);text-decoration:none;font-size:12px}} td.ev a:hover{{text-decoration:underline}}
.fix{{color:var(--accent);font-size:11px;cursor:help}}
.mono{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px}}
.ok-mark{{color:var(--ok);font-weight:600}} .miss-mark{{color:var(--no);font-weight:600}}
.steps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:14px 0}}
.step{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px}}
.step .t{{font-weight:650;font-size:13.5px;margin-bottom:6px}}
.step .d{{font-size:13px;color:#3d4650}}
.flow{{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:14px 0 4px;font-size:12.5px}}
.flow span.node{{background:#fff;border:1px solid var(--line);border-radius:8px;padding:7px 11px}}
.flow span.arrow{{color:#9aa4ae}}
.note{{background:#fff;border-left:3px solid var(--accent);padding:12px 16px;border-radius:0 8px 8px 0;margin:14px 0;font-size:13.5px}}
.warnbox{{background:var(--warnbg);border-left:3px solid var(--warn);padding:12px 16px;border-radius:0 8px 8px 0;margin:14px 0;font-size:13.5px}}
footer{{margin-top:44px;border-top:1px solid var(--line);padding-top:16px;font-size:12.5px;color:var(--muted)}}
a{{color:var(--accent)}}
</style></head><body><div class="wrap">
<header>
<div class="kicker">Composio &middot; AI Product Ops Intern &middot; take-home</div>
<h1>100 apps, researched by an agent I built &mdash; and checked by hand</h1>
<p class="lede">Which apps could become agent toolkits today, and why the rest can't. Every row below was produced by a pipeline that finds each vendor's docs, reads them and extracts the auth model, the access path and the API surface. 15 apps were then re-read by hand; that check took the agent's accuracy from {acc["pass1"]["accuracy"]}% to {acc["pass3"]["accuracy"]}%.</p>
<div class="meta"><span>100 apps, 10 categories</span><span>Research agent: Python, no paid APIs</span><span>Hand-verified sample: 15 apps</span><span>December 2026</span></div>
</header>

<h2><span class="n">01</span>The findings</h2>
<div class="grid">
  <div class="card"><span class="big">{any_mcp}%</span><span class="lab">of the 100 ship an MCP server ({official_mcp} official, {mcp_counts.get("community",0)} community-built)</span></div>
  <div class="card"><span class="big">{pct(access_counts.get("self-serve",0), n)}</span><span class="lab">self-serve: a developer can get credentials free or on a trial ({access_counts.get("self-serve",0)} apps)</span></div>
  <div class="card"><span class="big">{pct(access_counts.get("gated",0), n)}</span><span class="lab">gated: paid plan, admin approval or a partnership ({access_counts.get("gated",0)} apps)</span></div>
  <div class="card"><span class="big">{oauth}/{apikey}</span><span class="lab">apps document OAuth 2.0 / an API key; {both} document both</span></div>
</div>

<div class="patterns">
<h3 style="margin-top:14px">What the 100 rows actually say</h3>
<ol>
<li><b>OAuth 2.0 is the default, not the exception.</b> {oauth} of {n} apps document OAuth, and {apikey} also document a static API key or token. {both} document both &mdash; the usual shape is OAuth for multi-tenant apps and a key for one-account scripts. The {neither} with no documented method are the interesting ones, not the OAuth crowd.</li>
<li><b>Access is the real blocker, not auth.</b> {access_counts.get("gated",0)} apps need a paid plan, admin approval or a partnership before a key exists; {access_counts.get("unclear",0)} publish docs but never a self-serve path. Only {access_counts.get("self-serve",0)} let a developer start free or on a trial.</li>
<li><b>The gated cluster is predictable.</b> {esc(gated_cats[0][0])} ({gated_cats[0][1]["gated"]}/{gated_cats[0][1]["n"]} gated), {esc(gated_cats[1][0])} ({gated_cats[1][1]["gated"]}/{gated_cats[1][1]["n"]}) and {esc(gated_cats[2][0])} ({gated_cats[2][1]["gated"]}/{gated_cats[2][1]["n"]}) are where the outreach lives: ads platforms, marketplaces and finance APIs are gated by policy, not by technology.</li>
<li><b>Easy wins sit in developer-native categories.</b> {esc(easy_cats[0][0])} ({easy_cats[0][1]["self"]}/{easy_cats[0][1]["n"]} self-serve), {esc(easy_cats[1][0])} ({easy_cats[1][1]["self"]}/{easy_cats[1][1]["n"]}) and {esc(easy_cats[2][0])} ({easy_cats[2][1]["self"]}/{easy_cats[2][1]["n"]}) already assume a developer will sign up and get a key in minutes. Build those toolkits first.</li>
<li><b>MCP is no longer a differentiator.</b> {official_mcp} vendors run their own MCP server. For a toolkits platform that means the connector layer is being commoditised and the value moves to the tool surface, scopes and reliability &mdash; and the {mcp_counts.get("none",0)} apps with no MCP are the clearest gap to sell into.</li>
</ol>
</div>

<h2><span class="n">02</span>The agent</h2>
<p>The pipeline is four steps, each one a file in the repo. It runs on cached inputs, so a reviewer can reproduce every row without an API key.</p>
<div class="flow"><span class="node">apps.json (100)</span><span class="arrow">&rarr;</span><span class="node">discover.py &middot; web search &rarr; doc URLs</span><span class="arrow">&rarr;</span><span class="node">fetch.py &middot; HTML &rarr; text</span><span class="arrow">&rarr;</span><span class="node">classify.py &middot; auth / access / API rules</span><span class="arrow">&rarr;</span><span class="node">pipeline.py &middot; cross-check + confidence</span><span class="arrow">&rarr;</span><span class="node">results.json</span></div>
<div class="steps">
<div class="step"><div class="t">1. Find the docs</div><div class="d">A search per app ("&lt;app&gt; API authentication documentation") is ranked by URL shape, vendor domain and title. Aggregators, blogs and code hosts are dropped. This one step is what broke the naive first pass.</div></div>
<div class="step"><div class="t">2. Read them</div><div class="d">Up to three documentation pages plus the pricing page per app, stripped to text. Where plain HTTP was refused (403, JS-only pages) the page was read through a real browser and the text cached in <span class="mono">data/browser/</span>.</div></div>
<div class="step"><div class="t">3. Classify</div><div class="d">Transparent keyword rules with weights, not a black box: OAuth / API key / Basic / Bearer / JWT / HMAC / SAML, self-serve vs gated signals, REST / GraphQL / webhooks, endpoint counts for breadth.</div></div>
<div class="step"><div class="t">4. Cross-check</div><div class="d">Two independent pages are classified separately; disagreement lowers confidence. A second search ("&lt;app&gt; MCP server") decides MCP, and only the vendor's own domain counts as official.</div></div>
</div>
<div class="note"><b>Where a human was needed.</b> Three places. (1) {len(no_docs)} apps ended with no documentation row at all (see below) &mdash; those rows say so instead of guessing. (2) The 15-app sample was read by hand, and the misses were fed back into the rules: a page that mentioned "partner program" in its navigation was wrongly gating Pipedrive; Telegram's <span class="mono">api_id/api_hash</span> wasn't recognised as a credential; Supabase's auth guide hid its API keys. (3) One evidence link (Gumroad) pointed at a third-party aggregator and was replaced with the vendor page. Everything a human changed is marked ✎ in the table.</div>

<h2><span class="n">03</span>The proof</h2>
<p>The agent is the app: <span class="mono">python3 agent/run2.py &amp;&amp; python3 agent/pipeline.py &amp;&amp; python3 agent/score.py</span> rebuilds the table, the accuracy numbers and this page from the cached data. Source and README: <a href="https://github.com/Gunjannnn30/composio-app-research">https://github.com/Gunjannnn30/composio-app-research</a>.</p>

<h2><span class="n">04</span>Verification</h2>
<p>15 apps were sampled across all 10 categories (every sixth app). For each, the doc page the agent cited was opened and read, plus the pricing page where access was in question. Three fields per app: primary auth, access, MCP. That is 45 judgements.</p>
<div class="grid">
  <div class="card"><span class="big">{acc["pass1"]["accuracy"]}%</span><span class="lab">pass 1 &mdash; guessed docs URLs, one page, loose keywords</span></div>
  <div class="card"><span class="big">{acc["pass2"]["accuracy"]}%</span><span class="lab">pass 2 &mdash; search-discovered docs, pricing pages, cross-check</span></div>
  <div class="card"><span class="big">{acc["pass3"]["accuracy"]}%</span><span class="lab">pass 3 &mdash; browser fallback, MCP search, rules fixed from the misses</span></div>
</div>
<div class="warnbox"><b>Read that last number honestly.</b> Pass 3 was measured on the same 15 apps used to fix the rules, so it is an in-sample score. A held-out sample would be lower; the errors it would find are the ones nobody has looked at yet. What is trustworthy is the direction: pass 1 was unusable ({acc["pass1"]["per_field"]["auth_ok"]}% on auth), and the loops fixed the specific failure modes listed below rather than nudging a number.</div>
<table><thead><tr><th>App</th><th>Auth (hand)</th><th>Auth (agent)</th><th></th><th>Access (hand)</th><th></th><th>MCP</th><th></th><th>Pass 1</th></tr></thead><tbody>
{''.join(ver_rows)}
</tbody></table>
<h3>What the misses were</h3>
<ul>
<li><b>Pass 1, auth, 27%:</b> it fetched marketing home pages instead of docs, so it read taglines. Salesforce "self-serve" and HubSpot "contact sales" came from the front page, not the API docs.</li>
<li><b>Pass 2, 91%:</b> the remaining three misses were Telegram (no keyword for <span class="mono">api_id/api_hash</span>), BigCommerce (its access lives on a pricing/trial page the crawler never reached) and Supabase (its auth guide is about SSO, not the API key the API actually uses).</li>
<li><b>Pass 3, 100% in-sample:</b> after adding the missing credential patterns and a strong-approval rule, the same sample is clean. The known remaining defect is not in this sample: {len(no_docs)} apps have no documentation row at all.</li>
</ul>

<h2><span class="n">05</span>What defeated the agent</h2>
<p>Only {len(no_docs)} apps ended with no docs row at all: {", ".join(no_docs)}. Everything else was recovered one way or another. Cloudflare 403s on Salesforce and Salesforce Commerce Cloud, a 202 challenge on Binance, and a JS-only shell on Airtable, Lark, QuickBooks and Xero all came through a real browser, as did Threads and iPayX, which is how {browser_rows} of the 100 rows got their page. For the {len(no_docs)} that remain, the honest finding is the one the brief allows: no public docs found, so treat them as gated or not public.</p>

<h2><span class="n">06</span>All 100</h2>
<table><thead><tr><th>#</th><th>App</th><th>What it does</th><th>Auth</th><th>Access</th><th>API</th><th>MCP</th><th>Evidence</th></tr></thead><tbody>
{''.join(table_rows)}
</tbody></table>
<footer>Built from the 100-app list in the assignment. Every row cites the page it came from; ✎ marks a field a human corrected. Accuracy figures come from <span class="mono">agent/score.py</span> against <span class="mono">agent/audit.json</span>.</footer>
</div></body></html>"""

open("index.html", "w").write(html_doc)
open("site/index.html", "w").write(html_doc)
print("wrote index.html and site/index.html", len(html_doc), "bytes")
print("patterns:", oauth, apikey, both, neither, dict(access_counts), dict(mcp_counts))
