"""The research agent: discovery -> fetch -> classify -> cross-check -> record.

Inputs (all cached, so a run is reproducible):
  data/search_cache.json   web-search results per app ("<app> API authentication documentation")
  data/mcp_cache.json      web-search results per app ("<app> MCP server Model Context Protocol")
  data/pages2/             fetched documentation pages
  data/browser/            pages read through a real browser when plain HTTP was refused
  data/home/               vendor home pages (one-line description)

Output: data/results_final.json
"""
import json, os, re
import classify, discover, research2

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")

MCP_DIRS = ("smithery.ai", "mcp.so", "glama.ai", "mcpservers.org", "mcpmarket.com", "composio.dev",
            "github.com", "modelcontextprotocol.io", "pulsemcp.com", "mcp-server")

def load(name):
    p = os.path.join(D, name)
    return json.load(open(p)) if os.path.exists(p) else {}

def page_text(n, kind):
    p = os.path.join(D, "pages2", f"{n:03d}-{kind}.json")
    if not os.path.exists(p):
        return None
    j = json.load(open(p))
    if j.get("status") == 200 and len(j.get("text") or "") > 300:
        return j
    return None

def vendor_domain(app):
    hint = (app.get("hint") or "").lower()
    hint = hint.split(" (")[0].split("/")[0]
    if "." in hint and " " not in hint:
        return hint
    return None

def brand_tokens(app):
    name = re.sub(r"\(.*?\)", "", app["app"]).lower()
    toks = [t for t in re.split(r"[^a-z0-9]+", name) if len(t) > 3]
    dom = vendor_domain(app)
    if dom:
        toks.append(dom.split(".")[0])
    return toks

def vendor_hosts_for(app, cache):
    """Hosts that show up as this vendor's own docs across the docs search."""
    toks = brand_tokens(app)
    hosts = set()
    for r in (cache.get(str(app["n"])) or []):
        host = re.sub(r"^https?://", "", r.get("url") or "").split("/")[0].lower()
        if any(t in host for t in toks) and any(k in host for k in ("docs.", "developer", "api.", "www.")):
            hosts.add(host)
    return hosts

def mcp_finding(app, results, vendor_hosts=()):
    """official = vendor's own docs/domain; community = registry, directory or third-party repo."""
    toks = brand_tokens(app)
    dom = vendor_domain(app)
    best = ("none", "")
    for r in results or []:
        title = (r.get("title") or "")
        url = (r.get("url") or "")
        host = re.sub(r"^https?://", "", url).split("/")[0].lower()
        if not re.search(r"\bmcp\b|model context protocol", title + " " + url, re.I):
            continue
        alias = any(t in host for t in toks) and any(
            t in host for t in toks) and host in vendor_hosts
        exact = bool(dom) and (host == dom or host.endswith("." + dom))
        docshost = host.startswith(("docs.", "developer.", "developers.", "mcp.", "api.")) and any(t in host for t in toks)
        if exact or docshost or alias:
            return "official", url
        if any(d in host for d in MCP_DIRS) and any(t in (title + url).lower() for t in toks):
            if best[0] == "none":
                best = ("community", url)
    return best

def one_line(app, cache, home):
    h = home.get(str(app["n"])) or {}
    d = (h.get("desc") or "").strip()
    if d:
        return re.sub(r"\s+", " ", d)[:180]
    for r in (cache.get(str(app["n"])) or []):
        for hl in (r.get("highlights") or []):
            s = re.sub(r"^[#\s*-]+", "", hl).strip()
            s = re.sub(r"\s+", " ", s)
            if len(s) > 40:
                return s[:180]
    return ""

def run(app):
    n = app["n"]
    cache = discover.load()
    mcp_cache = load("mcp_cache.json")
    home = load("home.json") if os.path.exists(os.path.join(D, "home.json")) else {}
    if not home:
        home = {}
        for f in os.listdir(os.path.join(D, "home")):
            if f.endswith(".json"):
                home[str(int(f.split(".")[0]))] = json.load(open(os.path.join(D, "home", f)))
    docs, texts = [], []
    for kind in ("d0", "d1", "d2"):
        p = page_text(n, kind)
        if p:
            docs.append(p); texts.append(p["text"])
    pricing = page_text(n, "pricing")
    browser = os.path.join(D, "browser", f"{n:03d}.json")
    if not texts and os.path.exists(browser):
        b = json.load(open(browser))
        if len(b.get("text") or "") > 200:
            docs.append({"url": b["url"], "text": b["text"], "is_auth": True})
            texts.append(b["text"])
    highlights = "\n".join("\n".join(r.get("highlights") or []) for r in (cache.get(str(n)) or []))
    all_text = "\n".join(texts) + "\n" + highlights

    rec = {"n": n, "app": app["app"], "category": app["category"], "hint": app["hint"]}
    rec["what"] = one_line(app, cache, home)

    # ---- auth
    page_auth = [(bool(p.get("is_auth")), research2.auth_from_page(p["text"])) for p in docs]
    if page_auth:
        auth, _ = research2.combine_auth(page_auth)
    else:
        auth, _ = research2.combine_auth([(False, research2.auth_from_page(highlights))])
    rec["auth"] = auth

    # ---- gating
    gate = research2.gating_from("\n".join(texts) or highlights, (pricing or {}).get("text", ""))
    ss_docs = classify.hits("\n".join(texts) or highlights, classify.SELF_SERVE)
    ga_docs = classify.hits("\n".join(texts) or highlights, classify.GATED)
    pricing_text = (pricing or {}).get("text", "")
    strong = classify.hits("\n".join(texts) or highlights, classify.STRONG_GATED)
    if strong >= 1:
        gate = "partner-or-contact-sales"
    elif classify.hits(pricing_text, classify.SELF_SERVE) >= 2 and classify.hits(pricing_text, classify.GATED) <= 2:
        gate = "self-serve"
    elif ss_docs >= 2 and ga_docs <= 1:
        gate = "self-serve"
    elif ss_docs >= 1 and classify.hits(pricing_text, classify.GATED) >= 1:
        gate = "trial-then-paid"
    elif ga_docs >= 2 and ss_docs == 0:
        gate = "partner-or-contact-sales"
    elif classify.hits(pricing_text, classify.SELF_SERVE + classify.TRIAL) >= 2 and ga_docs == 0:
        gate = "trial-then-paid"
    rec["gating"] = gate

    # ---- api surface
    api = classify.score_api([{"text": all_text}])
    mcp_status, mcp_url = mcp_finding(app, mcp_cache.get(str(n)), vendor_hosts_for(app, cache))
    api["mcp"] = mcp_status
    api["mcp_evidence"] = mcp_url
    rec["api"] = api

    # ---- evidence + verdict
    rec["docs_url"] = docs[0]["url"] if docs else ""
    rec["evidence"] = [u for u in [rec["docs_url"], (pricing or {}).get("url"), mcp_url] if u]
    have = bool(docs) or len(highlights) > 400
    if not have:
        v, blocker = "blocked", "no public documentation found by the agent"
    elif gate == "partner-or-contact-sales":
        v, blocker = "gated", "credentials need a paid plan, partnership or admin approval"
    elif gate == "unknown":
        v, blocker = "unclear", "auth documented, but no public self-serve path found"
    elif not api["styles"]:
        v, blocker = "unclear", "docs found but no REST/GraphQL surface described"
    else:
        v, blocker = "buildable", ""
    rec["verdict"], rec["blocker"] = v, blocker

    # ---- confidence + cross-check
    conf = 0.3
    conf += 0.25 if docs else (0.1 if highlights else 0)
    conf += 0.2 if auth else 0
    conf += 0.15 if gate != "unknown" else 0
    conf += 0.1 if api["styles"] else 0
    agree = []
    if len(page_auth) > 1:
        a = [max(d, key=d.get) for _, d in page_auth if d]
        if len(a) > 1:
            agree.append(a[0] == a[1])
    rec["agreement"] = round(sum(agree) / len(agree), 2) if agree else None
    if rec["agreement"] is not None:
        conf += 0.1 * rec["agreement"]
    rec["confidence"] = round(min(conf, 0.97), 2)
    rec["source"] = "browser+search" if docs and os.path.exists(browser) else ("search" if not docs else "http")
    return rec

def main():
    apps = json.load(open(os.path.join(HERE, "apps.json")))
    out = [run(a) for a in apps]
    json.dump(out, open(os.path.join(D, "results_final.json"), "w"), indent=1)
    import collections
    print(collections.Counter(r["gating"] for r in out))
    print(collections.Counter(r["verdict"] for r in out))
    print(collections.Counter(r["api"]["mcp"] for r in out))
    print("no auth:", sum(1 for r in out if not r["auth"]), "no what:", sum(1 for r in out if not r["what"]))

if __name__ == "__main__":
    main()
