"""Fetch layer: polite HTTP GET -> readable text + meta description."""
import re, time, requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
HEAD = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"}

def clean(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript", "svg"]):
        t.decompose()
    title = (soup.title.get_text(strip=True) if soup.title else "")[:200]
    desc = ""
    m = soup.find("meta", attrs={"name": "description"})
    if not m:
        m = soup.find("meta", attrs={"property": "og:description"})
    if m:
        desc = (m.get("content") or "").strip()
    text = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True))
    return {"title": title, "desc": desc[:400], "text": text}

def get(url, timeout=12):
    try:
        r = requests.get(url, headers=HEAD, timeout=timeout, allow_redirects=True)
        out = {"url": url, "final_url": r.url, "status": r.status_code}
        ctype = r.headers.get("content-type", "")
        if "html" in ctype:
            out.update(clean(r.text))
        else:
            out.update({"title": "", "desc": "", "text": ""})
        return out
    except Exception as e:
        return {"url": url, "final_url": url, "status": 0, "error": type(e).__name__, "title": "", "desc": "", "text": ""}

def candidates(app):
    """Docs URLs worth trying for one app, most specific first."""
    hint = (app.get("hint") or "").strip()
    hint = re.sub(r"\(.*?\)", "", hint).strip().rstrip("/")
    urls = []
    if hint and "." in hint and " " not in hint:
        base = hint if hint.startswith("http") else "https://" + hint
        urls.append(base)
        for p in ("/docs", "/docs/api", "/api", "/developers", "/developer", "/api-docs", "/docs/api-reference"):
            urls.append(base + p)
    elif hint:
        urls.append("https://" + re.sub(r"[^a-z0-9.-]", "", hint.lower()))
    # de-dup, keep order
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u); out.append(u)
    return out
