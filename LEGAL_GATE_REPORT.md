# Legal gate report — whichcabin.com

Branch: `legal-gate-2027-01` (draft PR only; do not merge or deploy).  
Checked: 2027-01-01. Operator: Joshua Israel Ventures LLC (Florida).  
Overlapping open PRs at start of sprint: **#15** (SEO Celebrity/solo/Royal guides), **#16** (US embarkation port guides), also **#13** (GA4 Consent Mode — conflicts with this branch’s conservative gating), **#14** (29 Dec SEO), **#12** (sister-ship layouts).

This report does **not** claim zero risk or legal compliance.

| domain | exact URL | observed issue | priority | current evidence | fix made | test results | unresolved requirement / owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| whichcabin.com | Sitewide deck noise maps / quiet-deck tables derived from CruiseMapper; dataset was `_build/decks.json` | CruiseMapper ToU (personal/non-commercial caching; no commercial reproduction / systematic collection without written consent). No written commercial rights in repo. | P0 | ToU https://www.cruisemapper.com/terms-of-use checked 2027-01-01; methodology/README historically cite CM labels 15–20 Nov 2026; `robots.txt` light check returned 403 | Moved dataset to `_legal_hold/cruisemapper/decks.json` + README; `LEGAL_HOLD_CRUISEMAPPER` default true; `analyse()` blocked; ship pages rebuild to official plan links + timestamped facts + hold notice; CM guide tables replaced via `_build/hold_guides.py`; URLs stay 200 | `build.py --launch` 113 pages; `check.py --launch` issues 0; `legal_gate.py check --no-queue` 0 HOLD_REVIEW; ship HTML has no CM label tables | Written commercial rights before any restore — **counsel / Joshua**. Do not flip flag without proof. |
| whichcabin.com | `/ships/*` prior CM-cited notes/FAQs in `_build/ships.py` | Source still contains CM-derived narratives (preserved as evidence) | P0 | Grep of `_build/ships.py` for CruiseMapper | Held render path filters `SHIP_EXTRA` / `SHIP_FAQS` mentioning CM / deck labels; class `notes` not rendered on held pages | Grep of built `ships/*/index.html`: no “according to CruiseMapper” body prose | Deeper counsel review of residual CM prose in source if ever re-enabled — **counsel** |
| whichcabin.com | Cruise line logos / photos | Risk of unlicensed brand/photo use | P0 | `image-policy`; `/assets/*.jpg` are AI thumbs; no cruise-line logo files in assets | Confirmed not displayed; image-policy updated; logos remain off display | Visual/policy check; license-manifest rows | AI generation receipts not in repo — **Joshua** retain proofs. Live site may differ — port after approve. |
| whichcabin.com | Deck / cabin data timestamps | Accuracy / source-age requirement | P0 | Ship facts had `checked` dates; deck maps lacked hold stamp | Ship tables: “Facts last checked …” + “CruiseMapper-derived deck listing held …” | Sample `/ships/icon-of-the-seas/` shows both timestamps | Ongoing fact re-checks after refits — **Joshua** |
| whichcabin.com | Live https://whichcabin.com/ consent vs branch | Live loads `gtag/js` + `adsbygoogle` before Accept; analytics granted outside EEA by default; no GPC auto-reject; live-only ahead of repo | P0 | Playwright live: 9–10 tracking/ad requests before interaction; `consent.js` differs from branch | Branch: no gtag fetch until Accept; Consent Mode v2 all denied by default; ads script empty; equal Accept/Reject; Cookie settings withdraw; GPC via `navigator.globalPrivacyControl`; `page_location` stripped of query | Local consent test: 0 tracking before consent / after reject; GPC stores `rejected`. Live still fails (expected until deploy) | **Do not deploy** until Joshua approves. Port must reconcile with open **PR #13** (looser GA). Live AdSense script — **Joshua** |
| whichcabin.com | Google-certified CMP for personalised ads EEA/UK/CH | Not implemented | P0 / monitor | Privacy + ad-disclosure text | Ads detached in repo build; privacy states certified CMP unresolved; ad storage denied | Consent test local: accept loads GA only (ads still denied in consent update) | Certified CMP before personalised EEA ads — **Joshua** |
| whichcabin.com | Privacy / ad-disclosure vs behavior | Live privacy/ads contradict branch | P1 | Live HTML includes AdSense + always-on GA | Privacy/ad-disclosure rewritten to match branch behavior (empty ads.txt, no AdSense script, GA after Accept only) | Legal-pages check: required pages exist; LLC on privacy/terms/disclaimer/copyright/ad-disclosure; broken internal links 0; live GET 200 | Live-only content fix must be ported — **Joshua** after merge approval |
| whichcabin.com | Accessibility WCAG 2.2 AA target | Need automated baseline | P1 | axe-core 4.10.2 | No code change required for critical/serious | axe on `/`, `/ships/icon-of-the-seas/`, `/privacy/`: **0 violations** (passes 25/28/23) | Automated only — not a conformance claim; manual SR/keyboard spot-check still open — **qualified engineer** |
| whichcabin.com | Legal pages inventory | Presence / LLC / links | P1 | Required legal set | About/contact point to terms for operator; LLC line on LEGAL set | Local files OK; live GET 200; HEAD without UA was 403 (CF) | Contact form processor FormSubmit retention — **counsel** if PII review needed |
| whichcabin.com | Cloudflare Web Analytics beacon | Loads without consent | monitor | Footer `beacon.min.js` token present | Left per brief (keep CF IDs); privacy describes cookieless aggregate | Consent test records CF separately; not counted as pass-fail for GA/ads | Confirm CF analytics classification remains acceptable — **Joshua / counsel** |
| whichcabin.com | Historic CSVs / import scrapers in-repo | Search for scrape/import pipelines | P0 audit | No historic CSV datasets in repo root; decks.json is the held corpus; raw CM HTML path not in repo | Hold + README note; no new scrape | Repo search | Confirm no offline caches republished — **Joshua** |
| whichcabin.com | Brand / DBA / trademark clearance | Portfolio P1 | monitor | Which Cabin trade name on legal pages | No change beyond accurate LLC naming on legal pages | n/a | Trademark clearance — **counsel** |
| whichcabin.com | Consent UI equal Accept/Reject + withdraw | Required by brief | P1 | Banner buttons + `#cookie-settings` | CSS equal prominence; withdraw via Cookie settings | Local consent: equal buttons present; withdraw→accept→reject works | no finding adequate on branch |
| whichcabin.com | axe/pa11y serious issues on scanned pages | — | — | — | — | **no finding** (0 violations on 3 pages) | Manual a11y remain |
| whichcabin.com | Broken internal links on changed pages | — | — | — | — | **no finding** (0 broken) | — |

## Tests run

| Test | Command / method | Result |
| --- | --- | --- |
| Launch build | `python3 _build/build.py --launch` | 113 pages LAUNCH |
| Static check | `python3 _build/check.py --launch` | issues 0 |
| Legal gate | `python3 _build/legal_gate.py check --no-queue` | 0 HOLD_REVIEW |
| Consent (Playwright) | `python3 _build/consent_test.py` → `/opt/cursor/artifacts/consent_test.json` | Local US/EEA-like/GPC: **pass** (0 tracking before consent / after reject; GPC auto-reject). Live: **fail** (gtag+AdSense before consent; GPC not honored) — live-only |
| axe-core | `python3 _build/a11y_scan.py` → `/opt/cursor/artifacts/a11y_scan.json` | 0 violations on home, Icon ship, privacy |
| Legal pages + links | `python3 _build/legal_pages_check.py` | Local OK; live GET 200 with LLC on core legal pages |
| License manifest | `license-manifest.csv` | Present at repo root |

## Unverified / owners

1. **Counsel / Joshua** — written CruiseMapper commercial rights before restoring held outputs.  
2. **Joshua** — deploy approval; reconcile live Pages build + PR #13 vs this conservative consent.  
3. **Joshua** — retain AI image generation receipts; confirm `cabins-for-five.jpg` vs `connecting-cruise-cabins.jpg`.  
4. **Joshua** — Google-certified CMP before personalised EEA/UK/CH ads.  
5. **Qualified engineer** — manual WCAG keyboard/screen-reader pass beyond axe.  
6. **Counsel** — FormSubmit as processor; trademark/DBA clearance.

## Note on live vs repo

Live Cloudflare Pages is **ahead** of this branch for consent/ads (always-on GA outside EEA region defaults; AdSense script in head). Repo-side fix is in this PR. Do not treat merging as deploy.
