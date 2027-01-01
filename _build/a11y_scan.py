#!/usr/bin/env python3
"""axe-core scan on home + 2 key pages (local branch build)."""
import json, sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765"
PAGES = ["/", "/ships/icon-of-the-seas/", "/privacy/"]
AXE = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js"

def main():
    report = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        for path in PAGES:
            page.goto(BASE + path, wait_until="networkidle", timeout=60000)
            page.add_script_tag(url=AXE)
            page.wait_for_function("() => typeof axe !== 'undefined'")
            result = page.evaluate("""async () => {
              const r = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'] } });
              return {
                url: location.href,
                violations: r.violations.map(v => ({
                  id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length,
                  samples: v.nodes.slice(0,3).map(n => n.target)
                })),
                passes: r.passes.length,
                incomplete: r.incomplete.length
              };
            }""")
            report.append(result)
        browser.close()
    print(json.dumps(report, indent=2))
    severe = [v for page in report for v in page["violations"] if v.get("impact") in ("critical", "serious")]
    return 1 if severe else 0

if __name__ == "__main__":
    sys.exit(main())
