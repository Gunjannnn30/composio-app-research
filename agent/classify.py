"""Rule layer: turns fetched page text into structured research fields.

Deliberately transparent: every field is a scored keyword rule so a reviewer can
audit why the agent said what it said.
"""
import re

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

SELF_SERVE = [r"free (tier|plan|forever|account|sandbox)", r"start for free", r"sign up free",
              r"free to (start|use|try)", r"get (your|an) api key", r"create (an|your) api key",
              r"developer (account|sandbox)", r"api key in (the|your) (dashboard|settings)",
              r"no credit card", r"self[-\s]?serve"]
TRIAL = [r"\btrial\b", r"14[-\s]day", r"sandbox", r"free (developer|test) (account|store)"]
GATED = [r"contact sales", r"talk to sales", r"request a demo", r"book a demo", r"request access",
         r"apply (for|to) (access|the)", r"partner (program|agreement)", r"enterprise (plan|tier|only)",
         r"requires? (admin|approval)", r"admin approval", r"marketplace review", r"paid plan",
         r"upgrade to (a )?paid", r"invite[-\s]only"]
SELF_SERVE += [r"register (your |an )?(app|application)", r"create (your |an )?(app|application)",
               r"free (plan|tier)", r"developer portal"]
STRONG_GATED = [r"requires? (explicit )?approval", r"apply (for|to) (access|the \w+ partner)",
                r"subject to approval", r"access is (restricted|limited) to",
                r"approval from", r"must be approved", r"contact (your|our) account (manager|executive)"]
REST = [r"\brest\b", r"rest api", r"http api", r"\bendpoints?\b"]
GRAPHQL = [r"graphql"]
WEBHOOK = [r"webhook"]
MCP = [r"\bmcp\b", r"model context protocol"]
ENDPOINT = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+[/\"`]|/v\d+/[a-z]", re.I)

def hits(text, pats):
    return sum(len(re.findall(p, text, re.I)) for p in pats)

def score_auth(pages):
    """pages: list of {url,text,is_auth}. Returns labels + evidence url."""
    scores, evidence = {}, {}
    for p in pages:
        if not p.get("text"):
            continue
        weight = 2 if p.get("is_auth") else 1
        for label, pats in AUTH_RULES:
            n = hits(p["text"], pats)
            if n:
                scores[label] = scores.get(label, 0) + n * weight
                if label not in evidence or weight == 2:
                    evidence[label] = p["url"]
    labels = [l for l, s in sorted(scores.items(), key=lambda kv: -kv[1]) if s >= 2]
    if not labels and scores:
        labels = [max(scores, key=scores.get)]
    return labels[:3], evidence

def score_gating(pages):
    ss = sum(hits(p.get("text", ""), SELF_SERVE) for p in pages)
    tr = sum(hits(p.get("text", ""), TRIAL) for p in pages)
    ga = sum(hits(p.get("text", ""), GATED) for p in pages)
    ev = None
    for p in pages:
        if p.get("text") and hits(p["text"], SELF_SERVE + TRIAL):
            ev = p["url"]; break
    if not ev:
        for p in pages:
            if p.get("text") and hits(p["text"], GATED):
                ev = p["url"]; break
    if ss >= 2 and ga <= ss:
        g = "self-serve"
    elif ss >= 1 and ga > ss:
        g = "trial-then-paid"
    elif tr >= 2 and ga <= tr:
        g = "trial-then-paid"
    elif ga >= 2:
        g = "partner-or-contact-sales"
    elif ss or tr:
        g = "self-serve"
    else:
        g = "unknown"
    return g, ev, {"self_serve_hits": ss, "trial_hits": tr, "gated_hits": ga}

def score_api(pages):
    text = "\n".join(p.get("text", "") for p in pages)
    style = []
    if hits(text, REST): style.append("REST")
    if hits(text, GRAPHQL): style.append("GraphQL")
    if hits(text, WEBHOOK): style.append("webhooks")
    n = len(ENDPOINT.findall(text))
    breadth = "small" if n < 20 else ("medium" if n < 150 else "large")
    return {"styles": style, "endpoint_mentions": n, "breadth": breadth, "mcp": bool(hits(text, MCP))}

def verdict(auth, gating, api, have_docs):
    if not have_docs:
        return "blocked", "no public documentation found by the agent"
    if not api["styles"]:
        return "blocked", "no documented public API surface found"
    if gating in ("partner-or-contact-sales",):
        return "gated", "credentials need a paid plan, partnership or admin approval"
    if gating == "unknown":
        return "unclear", "auth and access documented but no public self-serve path found"
    return "buildable", ""

def research(app, pages):
    auth, auth_ev = score_auth(pages)
    gating, gate_ev, gate_stats = score_gating(pages)
    api = score_api(pages)
    have_docs = any(p.get("text") and p.get("status") == 200 for p in pages)
    v, blocker = verdict(auth, gating, api, have_docs)
    desc = next((p.get("desc") for p in pages if p.get("desc")), "") or \
           next((p.get("title") for p in pages if p.get("title")), "")
    conf = 0.0
    if have_docs: conf += 0.4
    if auth: conf += 0.25
    if gating != "unknown": conf += 0.2
    if api["styles"]: conf += 0.15
    return {
        "what": re.sub(r"\s+", " ", desc)[:180],
        "auth": auth,
        "auth_evidence": auth_ev,
        "gating": gating,
        "gating_evidence": gate_ev,
        "gating_stats": gate_stats,
        "api": api,
        "verdict": v,
        "blocker": blocker,
        "confidence": round(conf, 2),
        "docs_url": next((p["url"] for p in pages if p.get("status") == 200 and p.get("text")), ""),
    }
