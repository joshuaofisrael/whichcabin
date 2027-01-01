#!/usr/bin/env python3
"""Consent network/storage test for whichcabin (local branch build + live)."""
import json, re, sys
from playwright.sync_api import sync_playwright

TRACK = re.compile(
    r"(googletagmanager|google-analytics|googleads|pagead2|adsbygoogle|doubleclick|fundingchoices|googlesyndication)",
    re.I,
)
CF = re.compile(r"cloudflareinsights|beacon\.min\.js", re.I)

TARGETS = {
    "local": "http://127.0.0.1:8765",
    "live": "https://whichcabin.com",
}
PAGES = ["/", "/privacy/", "/ships/icon-of-the-seas/"]

CONTEXTS = {
    "US": dict(locale="en-US", timezone_id="America/New_York", extra_http_headers={}),
    "EEA-like": dict(locale="de-DE", timezone_id="Europe/Berlin", extra_http_headers={}),
    "GPC": dict(locale="en-US", timezone_id="America/New_York", extra_http_headers={"Sec-GPC": "1"}),
}


def collect(page):
    reqs = []
    def on_req(r):
        u = r.url
        if TRACK.search(u) or CF.search(u):
            reqs.append(u)
    page.on("request", on_req)
    return reqs


def snap(page):
    cookies = page.context.cookies()
    ls = page.evaluate("() => { const o={}; for (let i=0;i<localStorage.length;i++){const k=localStorage.key(i); o[k]=localStorage.getItem(k);} return o; }")
    return cookies, ls


def run_flow(browser, base, label, ctx_opts, path="/"):
    out = {"base": base, "context": label, "path": path, "note": "Real geo-IP cannot be simulated; locale/timezone only. Sec-GPC header alone is not readable by client JS on static hosting; GPC contexts also set navigator.globalPrivacyControl=true to mirror browsers that send Sec-GPC."}
    context = browser.new_context(**{k: v for k, v in ctx_opts.items() if k != "extra_http_headers"},
                                  extra_http_headers=ctx_opts.get("extra_http_headers") or None)
    if "GPC" in label:
        context.add_init_script("Object.defineProperty(Navigator.prototype, 'globalPrivacyControl', { get: () => true });")
    page = context.new_page()
    reqs = collect(page)
    page.goto(base + path, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(1500)
    c0, ls0 = snap(page)
    out["before"] = {
        "tracking_or_ad_requests": [u for u in reqs if TRACK.search(u)],
        "cf_beacon_requests": [u for u in reqs if CF.search(u)],
        "cookies": [{"name": c["name"], "domain": c.get("domain")} for c in c0],
        "localStorage": ls0,
        "banner_visible": page.locator("#consent-banner:not([hidden])").count() > 0,
        "accept_reject_equal": page.locator("#consent-accept").count() == 1 and page.locator("#consent-reject").count() == 1,
        "cookie_settings_link": page.locator("#cookie-settings").count() > 0,
    }
    # Reject path (fresh). Skip click when GPC already closed the banner.
    banner_open = page.locator("#consent-banner:not([hidden])").count() > 0
    if banner_open and page.locator("#consent-reject").count():
        before_len = len(reqs)
        page.locator("#consent-reject").click()
        page.wait_for_timeout(1000)
        c1, ls1 = snap(page)
        out["after_reject"] = {
            "new_tracking_or_ad_requests": [u for u in reqs[before_len:] if TRACK.search(u)],
            "cookies": [{"name": c["name"], "domain": c.get("domain")} for c in c1],
            "localStorage": ls1,
        }
    elif "GPC" in label:
        out["after_reject"] = {
            "note": "GPC auto-rejected; reject click skipped",
            "new_tracking_or_ad_requests": [],
            "localStorage": ls0,
            "cookies": [{"name": c["name"], "domain": c.get("domain")} for c in c0],
        }
    # Withdraw via cookie settings then Accept
    if page.locator("#cookie-settings").count():
        page.locator("#cookie-settings").click()
        page.wait_for_timeout(500)
        page.wait_for_selector("#consent-banner:not([hidden])", timeout=5000)
        before_len = len(reqs)
        page.locator("#consent-accept").click()
        page.wait_for_timeout(2000)
        c2, ls2 = snap(page)
        out["after_accept"] = {
            "new_tracking_or_ad_requests": [u for u in reqs[before_len:] if TRACK.search(u)],
            "cookies": [{"name": c["name"], "domain": c.get("domain")} for c in c2],
            "localStorage": ls2,
        }
        # Withdraw again
        page.locator("#cookie-settings").click()
        page.wait_for_timeout(400)
        page.wait_for_selector("#consent-banner:not([hidden])", timeout=5000)
        before_len = len(reqs)
        page.locator("#consent-reject").click()
        page.wait_for_timeout(1000)
        c3, ls3 = snap(page)
        out["after_withdraw"] = {
            "new_tracking_or_ad_requests": [u for u in reqs[before_len:] if TRACK.search(u)],
            "localStorage": ls3,
            "cookies": [{"name": c["name"], "domain": c.get("domain")} for c in c3],
        }
    context.close()
    return out


def main():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for name, base in TARGETS.items():
            for ctx_name, opts in CONTEXTS.items():
                try:
                    results.append(run_flow(browser, base, f"{name}/{ctx_name}", opts, "/"))
                    if name == "local" and ctx_name == "US":
                        results.append(run_flow(browser, base, f"{name}/{ctx_name}/privacy", opts, "/privacy/"))
                        results.append(run_flow(browser, base, f"{name}/{ctx_name}/ship", opts, "/ships/icon-of-the-seas/"))
                except Exception as e:
                    results.append({"base": base, "context": f"{name}/{ctx_name}", "error": str(e)})
        browser.close()
    print(json.dumps(results, indent=2))
    # Pass criteria for local branch: no tracking requests before consent / after reject
    failures = []
    for r in results:
        if r.get("error"):
            failures.append(r)
            continue
        if not str(r.get("context", "")).startswith("local/"):
            continue
        before = r.get("before", {})
        if before.get("tracking_or_ad_requests"):
            failures.append({"fail": "tracking before consent", **r})
        ar = r.get("after_reject", {})
        if ar.get("new_tracking_or_ad_requests"):
            failures.append({"fail": "tracking after reject", **r})
        if "GPC" in r.get("context", ""):
            if before.get("tracking_or_ad_requests"):
                failures.append({"fail": "GPC allowed tracking", **r})
            if before.get("localStorage", {}).get("whichcabin-consent") != "rejected":
                failures.append({"fail": "GPC did not store rejected", "context": r.get("context"), "ls": before.get("localStorage")})
    print("FAILURES", len(failures), file=sys.stderr)
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
