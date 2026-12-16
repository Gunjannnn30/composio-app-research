"""Accuracy of each pass against the hand-checked sample."""
import json

BIN = {"self-serve": "self-serve", "trial-then-paid": "self-serve",
       "partner-or-contact-sales": "gated", "unknown": "unknown"}

def norm_access(v):
    return BIN.get(v, "unknown")

def score(path, audit):
    d = {r["n"]: r for r in json.load(open(path))}
    rows = []
    for a in audit["apps"]:
        r = d.get(a["n"], {})
        pred_auth = set(r.get("auth") or [])
        auth_ok = bool(pred_auth & set(a["auth"]))
        access_ok = norm_access(r.get("gating")) == a["access"]
        mcp_pred = r.get("api", {}).get("mcp")
        mcp_any = bool(mcp_pred) and mcp_pred != "none"
        mcp_ok = mcp_any == a["mcp"]
        rows.append({"n": a["n"], "app": a["app"], "auth_ok": auth_ok, "access_ok": access_ok,
                     "mcp_ok": mcp_ok, "pred_auth": sorted(pred_auth), "pred_access": norm_access(r.get("gating")),
                     "pred_mcp": mcp_pred})
    fields = ["auth_ok", "access_ok", "mcp_ok"]
    acc = round(sum(1 for r in rows for f in fields if r[f]) / (len(rows) * 3) * 100, 1)
    per = {f: round(sum(1 for r in rows if r[f]) / len(rows) * 100, 1) for f in fields}
    return {"pass": path, "accuracy": acc, "per_field": per, "rows": rows}

def main():
    audit = json.load(open("audit.json"))
    out = {}
    for name, path in (("pass1", "data/results_v1.json"),
                       ("pass2", "data/results_pass2.json"),
                       ("pass3", "data/results_final.json")):
        out[name] = score(path, audit)
        print(name, out[name]["accuracy"], out[name]["per_field"])
    json.dump(out, open("data/accuracy.json", "w"), indent=1)

if __name__ == "__main__":
    main()
