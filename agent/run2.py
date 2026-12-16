"""Pass 2 run: discovery -> fetch -> classify -> cross-check."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from fetch import get
import discover, research2

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data", "pages2")
os.makedirs(CACHE, exist_ok=True)

def cached(url, n, kind):
    p = os.path.join(CACHE, f"{n:03d}-{kind}.json")
    if os.path.exists(p):
        return json.load(open(p))
    r = get(url)
    json.dump(r, open(p, "w"))
    return r

def pricing_url(app):
    hint = (app.get("hint") or "").lower()
    dom = None
    for h in (hint, (app.get("app") or "").lower().replace(" ", "") + ".com"):
        h = h.split(" (")[0].split("/")[0]
        if "." in h and " " not in h:
            dom = h; break
    return f"https://{dom}/pricing" if dom else None

def one(app, cache):
    urls = discover.rank(app, cache.get(str(app["n"])))
    pages = []
    for i, u in enumerate(urls):
        r = cached(u, app["n"], f"d{i}")
        if r.get("status") == 200 and len(r.get("text", "")) > 400:
            r["is_auth"] = ("auth" in u.lower() or "oauth" in u.lower() or "token" in u.lower())
            pages.append(r)
        if len(pages) == 3:
            break
    pu = pricing_url(app)
    pricing = cached(pu, app["n"], "pricing") if pu else None
    if pricing and pricing.get("status") != 200:
        pricing = None
    rec = {"n": app["n"], "app": app["app"], "category": app["category"], "hint": app["hint"]}
    rec.update(research2.research_v2(app, pages, pricing))
    rec["pricing_used"] = pu if pricing else None
    return rec

def main():
    apps = json.load(open(os.path.join(HERE, "apps.json")))
    cache = discover.load()
    out = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(one, a, cache) for a in apps]
        for i, f in enumerate(futs, 1):
            try: out.append(f.result())
            except Exception as e:
                out.append({"n": i, "error": repr(e)})
            if i % 20 == 0: print(f"  {i}", file=sys.stderr, flush=True)
    out.sort(key=lambda r: r.get("n", 0))
    json.dump(out, open(os.path.join(HERE, "data", "results_v2.json"), "w"), indent=1)
    ok = sum(1 for r in out if r.get("docs_url"))
    print(f"pass2: {len(out)} apps, {ok} with docs")

if __name__ == "__main__":
    main()
