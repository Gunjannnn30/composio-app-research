"""Pass 2: search-discovered docs, multi-page classification, cross-checks."""
import re
import classify

MCP_STRICT = [r"model context protocol", r"\bmcp server\b", r"\bmcp\b\s*(server|endpoint|integration)"]

def auth_from_page(text):
    out = {}
    for label, pats in classify.AUTH_RULES:
        n = classify.hits(text, pats)
        if n:
            out[label] = n
    return out

def combine_auth(page_auth):
    totals, pages_with = {}, {}
    for is_auth, d in page_auth:
        for label, n in d.items():
            w = 2 if is_auth else 1
            totals[label] = totals.get(label, 0) + n * w
            pages_with[label] = pages_with.get(label, 0) + 1
    keep = []
    for label, s in sorted(totals.items(), key=lambda kv: -kv[1]):
        if s >= 2 or pages_with.get(label, 0) >= 2:
            keep.append(label)
    if not keep and totals:
        keep = [max(totals, key=totals.get)]
    return keep[:3], totals

def gating_from(text, pricing_text=""):
    ss = classify.hits(text, classify.SELF_SERVE)
    tr = classify.hits(text, classify.TRIAL)
    ga = classify.hits(text, classify.GATED)
    if pricing_text:
        ss += classify.hits(pricing_text, classify.SELF_SERVE)
        tr += classify.hits(pricing_text, classify.TRIAL)
        ga += 2 * classify.hits(pricing_text, classify.GATED)
    if ga >= 3 and ga > ss + tr:
        return "partner-or-contact-sales"
    if ss >= 2 and ga <= ss:
        return "self-serve"
    if tr >= 2 or ss:
        return "trial-then-paid"
    if ga:
        return "partner-or-contact-sales"
    return "unknown"

def research_v2(app, pages, pricing):
    texts = [p["text"] for p in pages if p.get("text")]
    if not texts:
        return {"verdict": "blocked", "blocker": "no public documentation found by the agent",
                "auth": [], "gating": "unknown", "api": {"styles": [], "breadth": "unknown", "mcp": False},
                "confidence": 0.0, "agreement": 0.0, "docs_url": ""}
    page_auth = [(bool(p.get("is_auth")), auth_from_page(p["text"])) for p in pages if p.get("text")]
    auth, totals = combine_auth(page_auth)
    per_page_gate = [gating_from(p["text"], (pricing or {}).get("text", "") if i == 0 else "")
                     for i, p in enumerate([p for p in pages if p.get("text")])]
    gating = per_page_gate[0] if per_page_gate else "unknown"
    full = "\n".join(texts)
    api = classify.score_api([{"text": full}])
    api["mcp"] = bool(classify.hits(full, MCP_STRICT))
    agree = []
    if len(per_page_gate) > 1:
        agree.append(per_page_gate[0] == per_page_gate[1])
    if len(page_auth) > 1 and page_auth[0][1] and page_auth[1][1]:
        agree.append((max(page_auth[0][1], key=page_auth[0][1].get)) ==
                     (max(page_auth[1][1], key=page_auth[1][1].get)))
    agreement = round(sum(agree) / len(agree), 2) if agree else 0.0
    v, blocker = classify.verdict(auth, gating, api, True)
    conf = 0.45 + (0.2 if auth else 0) + (0.15 if gating != "unknown" else 0) + (0.1 if api["styles"] else 0) + 0.1 * agreement
    desc = next((p.get("desc") for p in pages if p.get("desc")), "")
    return {"what": re.sub(r"\s+", " ", desc)[:180], "auth": auth, "gating": gating,
            "api": api, "verdict": v, "blocker": blocker, "confidence": round(min(conf, 0.97), 2),
            "agreement": agreement, "docs_url": pages[0]["url"], "pages_used": [p["url"] for p in pages]}
