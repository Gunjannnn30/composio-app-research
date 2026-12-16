"""Discovery: pick the documentation URLs worth fetching for an app.

Input is a cached web-search response per app (data/search_cache.json), so a run
is reproducible offline. Regenerate the cache with search.py.
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
DOC_HINTS = ("docs.", "developer.", "developers.", "api.", "platform.", "learn.", "help.")
PATH_HINTS = ("/docs", "/doc", "/developer", "/api", "/reference", "/guide", "/rest", "/graphql", "openapi")

def load():
    return json.load(open(os.path.join(HERE, "data", "search_cache.json")))

def vendor_tokens(app):
    name = re.sub(r"\(.*?\)", "", app["app"]).lower()
    name = re.sub(r"[^a-z0-9 ]", "", name)
    toks = [t for t in name.split() if len(t) > 2]
    hint = re.sub(r"\(.*?\)", "", app.get("hint") or "").lower()
    dom = re.sub(r"^https?://", "", hint).split("/")[0]
    if dom and "." in dom:
        toks.append(dom.split(".")[0])
    return toks

def rank(app, results):
    """Score each search hit as a documentation source for this app."""
    toks = vendor_tokens(app)
    scored = []
    for r in results or []:
        url = (r.get("url") or "").lower()
        if not url.startswith("http"):
            continue
        if any(b in url for b in ("youtube.com", "reddit.com", "stackoverflow.com", "medium.com",
                                  "linkedin.com", "twitter.com", "x.com", "facebook.com",
                                  "n8n.io", "zapier.com", "make.com", "pipedream.com", "postman.com",
                                  "rapidapi.com", "github.com", "npmjs.com", "apis.io", "apis.guru")):
            continue
        s = 0.0
        if any(h in url for h in DOC_HINTS): s += 3
        if any(h in url for h in PATH_HINTS): s += 3
        if any(t in url for t in toks): s += 2
        title = (r.get("title") or "").lower()
        if any(k in title for k in ("api", "documentation", "docs", "developer", "reference")): s += 2
        if "authentication" in url or "auth" in title: s += 2
        s += max(0, 3 - (r.get("rank") or 5) * 0.5)
        scored.append((s, r))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for s, r in scored:
        if r["url"] in seen: continue
        seen.add(r["url"]); out.append(r["url"])
        if len(out) == 3: break
    return out
