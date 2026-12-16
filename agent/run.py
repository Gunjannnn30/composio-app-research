"""Orchestrator: crawl -> classify -> results JSON.

Usage:
  python3 run.py --pass 1     # docs page only
  python3 run.py --pass 2     # docs + auth page + pricing page, cross-checked
"""
import argparse, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from fetch import get, candidates
import classify

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data", "pages")
os.makedirs(CACHE, exist_ok=True)

def cache_path(n, kind):
    return os.path.join(CACHE, f"{n:03d}-{kind}.json")

def cached_get(url, n, kind):
    p = cache_path(n, kind)
    if os.path.exists(p):
        return json.load(open(p))
    r = get(url)
    json.dump(r, open(p, "w"))
    return r

AUTH_HINTS = ("auth", "oauth", "token", "api-key", "apikey", "access", "getting-started")

def best_docs(app):
    """First candidate that returns a real HTML page with substance."""
    for u in candidates(app):
        r = cached_get(u, app["n"], "docs")
        if r.get("status") == 200 and len(r.get("text", "")) > 600:
            return r
    return None

def extra_pages(app, docs):
    out = []
    hint = re.sub(r"\(.*?\)", "", app.get("hint") or "").strip().rstrip("/")
    if hint and "." in hint and " " not in hint:
        base = hint if hint.startswith("http") else "https://" + hint
        domain = re.sub(r"^https?://", "", base).split("/")[0]
        for kind, url in (("auth", f"https://{domain}/docs/authentication"),
                          ("pricing", f"https://{domain}/pricing")):
            r = cached_get(url, app["n"], kind)
            if r.get("status") == 200 and len(r.get("text", "")) > 400:
                out.append(r)
    return out

def one(app, pass_no):
    docs = best_docs(app)
    pages = []
    if docs:
        pages.append({**docs, "is_auth": any(h in docs["url"].lower() for h in AUTH_HINTS)})
    if pass_no >= 2:
        for r in extra_pages(app, docs):
            pages.append({**r, "is_auth": "auth" in r["url"].lower()})
    rec = {"n": app["n"], "app": app["app"], "category": app["category"], "hint": app["hint"]}
    rec.update(classify.research(app, pages))
    rec["pages"] = [{"url": p["url"], "status": p["status"], "chars": len(p.get("text", ""))} for p in pages]
    return rec

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pass", dest="pass_no", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    apps = json.load(open(os.path.join(HERE, "apps.json")))
    if a.limit:
        apps = apps[: a.limit]
    out = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(one, app, a.pass_no): app for app in apps}
        for i, f in enumerate(futs, 1):
            try:
                rec = f.result()
            except Exception as e:
                app = futs[f]
                rec = {"n": app["n"], "app": app["app"], "category": app["category"], "error": repr(e)}
            out.append(rec)
            if i % 10 == 0:
                print(f"  {i}/{len(apps)}", file=sys.stderr, flush=True)
    out.sort(key=lambda r: r["n"])
    name = "results_v1.json" if a.pass_no == 1 else "results_v2.json"
    json.dump(out, open(os.path.join(HERE, "data", name), "w"), indent=1)
    ok = sum(1 for r in out if r.get("docs_url"))
    print(f"pass {a.pass_no}: {len(out)} apps, {ok} with docs, wrote data/{name}")

if __name__ == "__main__":
    main()
