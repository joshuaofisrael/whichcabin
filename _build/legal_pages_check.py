#!/usr/bin/env python3
"""Legal pages presence + link check for whichcabin.com pages changed/held in this sprint."""
import os, re, sys, urllib.request
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = [
    "/privacy/", "/terms/", "/disclaimer/", "/copyright/", "/ad-disclosure/",
    "/contact/", "/about/", "/image-policy/", "/methodology/",
]
CHANGED = REQUIRED + ["/", "/ships/", "/ships/icon-of-the-seas/", "/guides/quietest-cruise-cabins/", "/lines/"]

class LinkFinder(HTMLParser):
    def __init__(self):
        super().__init__(); self.hrefs = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            d = dict(attrs)
            if "href" in d: self.hrefs.append(d["href"])

def main():
    rows = []
    for path in REQUIRED:
        fp = os.path.join(ROOT, path.strip("/") or ".", "index.html") if path != "/" else os.path.join(ROOT, "index.html")
        if path != "/" and not path.endswith("/"):
            fp = os.path.join(ROOT, path)
        else:
            fp = os.path.join(ROOT, path.lstrip("/"), "index.html") if path != "/" else os.path.join(ROOT, "index.html")
        ok = os.path.isfile(fp)
        text = open(fp, encoding="utf-8").read() if ok else ""
        has_llc = "Joshua Israel Ventures LLC" in text
        has_contact = "/contact/" in text
        rows.append({"page": path, "exists": ok, "names_LLC": has_llc or path not in ("/privacy/", "/terms/", "/disclaimer/", "/copyright/", "/ad-disclosure/"), "footer_or_body_ok": bool(text), "bytes": len(text)})
        if path in ("/privacy/", "/terms/", "/disclaimer/", "/copyright/", "/ad-disclosure/") and not has_llc:
            rows[-1]["names_LLC"] = False

    # Link check changed pages: internal links must resolve as files
    broken = []
    for path in CHANGED:
        fp = os.path.join(ROOT, "index.html") if path == "/" else os.path.join(ROOT, path.lstrip("/"), "index.html")
        if not os.path.isfile(fp):
            broken.append((path, "missing page")); continue
        html = open(fp, encoding="utf-8").read()
        p = LinkFinder(); p.feed(html)
        for href in p.hrefs:
            if href.startswith("#") or href.startswith("mailto:") or href.startswith("https://") or href.startswith("http://"):
                continue
            if href.startswith("/"):
                target = os.path.join(ROOT, href.lstrip("/"))
                if href.endswith("/"):
                    target = os.path.join(target, "index.html")
                elif not os.path.splitext(target)[1]:
                    # bare path
                    if os.path.isdir(target):
                        target = os.path.join(target, "index.html")
                    else:
                        target2 = target + "/index.html"
                        target = target2 if os.path.isfile(target2) else target
                if not os.path.isfile(target) and not os.path.isfile(os.path.join(ROOT, href.lstrip("/"))):
                    # assets and files
                    if not os.path.exists(os.path.join(ROOT, href.lstrip("/"))):
                        broken.append((path, href))
    print("LEGAL_PAGES")
    for r in rows:
        print(r)
    print("BROKEN_INTERNAL", len(broken))
    for b in broken[:50]:
        print(" ", b)
    # live fetch of legal pages (existence only)
    print("LIVE_GETS")
    for path in REQUIRED:
        try:
            req = urllib.request.Request(
                "https://whichcabin.com" + path,
                headers={"User-Agent": "whichcabin-legal-gate/1.0"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read()
                print(path, resp.status, "bytes", len(body), "LLC", b"Joshua Israel Ventures LLC" in body)
        except Exception as e:
            print(path, "ERR", e)
    return 1 if broken else 0

if __name__ == "__main__":
    sys.exit(main())
