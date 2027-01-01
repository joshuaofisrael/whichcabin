# Legal gate report — whichcabin.com

Branch: `legal-gate-2027-01` (draft PR only; do not merge or deploy).  
Checked: 2027-01-01. Operator: Joshua Israel Ventures LLC (Florida).  
**Owner policy change (1 Jan 2027):** public facts stay up with source credit; take down only clearly protected material (rule 2).

Overlapping open PRs: **#15**, **#16** (pending); also **#13** (GA4 consent — conflicts with this branch’s conservative gating), **#14**, **#12**.

This report does **not** claim zero risk or legal compliance.

## Policy application (copied data)

| Stays up (rule 1) | Comes down / stays off (rule 2) |
| --- | --- |
| Deck numbers, venue-on-deck labels, quiet/noise maps built as **our** diagrams from those facts | Cruise line / CruiseMapper **deck-plan images** (none were in display assets) |
| Ship stats (class, GT, capacity, service dates) with timestamps | Cruise line **logos and photos** (not displayed; image-policy) |
| Official cruise-line deck plan **links** | Word-for-word CruiseMapper **article** text / distinctive ratings prose as wholesale reprints (**no finding** in repo) |
| Guide pages that list factual quiet decks / avoid decks | Blank hold pages that stripped facts solely because CM also lists them — **restored** |
| Consent Mode v2 gating (privacy; unrelated to IP facts) | Live-only AdSense/GA before consent remains a **live vs repo** issue until deploy approval |

CruiseMapper ToU (https://www.cruisemapper.com/terms-of-use, checked 2027-01-01) requires accreditation/backlink for republication and separately restricts commercial exploitation and automated collection. This PR follows owner rule 1: **restate facts with credit/link**; it does **not** use the commercial-use clause as a reason to delete factual decks.

| domain | exact URL | observed issue | priority | current evidence | fix made | test results | unresolved / owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| whichcabin.com | Deck/cabin factual pages & `_build/decks.json` | Prior sprint held factual noise maps under blanket CM ToU reading | P0 | Owner policy 1 Jan 2027; ToU checked same day | Default `LEGAL_HOLD_CRUISEMAPPER=false`; restored `_build/decks.json`; archive kept under `_legal_hold/cruisemapper/`; methodology credits CM + line plans | Rebuild 113 pages; Icon ship shows deck map again; check/legal_gate clean | Counsel may still advise on commercial ToU tension — **counsel** (monitor, not a fact deletion) |
| whichcabin.com | Copied images / logos | Unlicensed photos/logos | P0 | `/assets/*.jpg` AI thumbs; no line logos | Remain off display; image-policy updated | Manifest | AI generation receipts — **Joshua** |
| whichcabin.com | Verbatim CM articles | Distinctive protected text | P0 | ships.py cites CM facts in WC prose | **no finding** of wholesale CM article reprints | Grep/review | Report disputed prose via contact — **Joshua** |
| whichcabin.com | Deck/cabin timestamps | Source age | P0 | Ship `checked` dates | Explicit “Deck / cabin data timestamp” on ship tables | Sample ship page | Refit re-checks — **Joshua** |
| whichcabin.com | Corrections / takedown | Need clear channel | P1 | `/contact/`, `/copyright/` | Added **Corrections and takedown requests** on contact + copyright | Legal-pages check | Monitor FormSubmit — **counsel** |
| whichcabin.com | Live consent vs branch | Live loads gtag+AdSense before Accept | P0 | Playwright live | Branch keeps conservative gating | Local consent pass; live fail (live-only) | Deploy/port + PR #13 — **Joshua** |
| whichcabin.com | Certified CMP | Not implemented | monitor | Privacy text | Ads detached in repo | — | Before personalised EEA ads — **Joshua** |
| whichcabin.com | axe home+Icon+privacy | Baseline | P1 | axe-core | — | **no finding** (re-run after restore) | Manual a11y — **engineer** |
| whichcabin.com | Legal pages + links | — | P1 | Required set | LLC on LEGAL set; takedown copy | **no finding** broken links | — |

## Net diff size (vs `origin/main`)

`git diff --shortstat origin/main...HEAD` after restore commit `f11046a`: **126 files changed, 7816 insertions(+), 467 deletions(-)**.  
Icon ship page ~21.8 KB (≈ main ~21.5 KB; prior hold build had cut it to ~13.5 KB). Extra bulk vs main is mainly consent/privacy tooling, `LEGAL_GATE_REPORT.md`, `license-manifest.csv`, dual `_build/decks.json` + archive copy under `_legal_hold/`, and methodology/contact copy — not fact deletion.

## Tests run

| Test | Result |
| --- | --- |
| `python3 _build/build.py --launch` | 113 pages LAUNCH |
| `python3 _build/check.py --launch` | issues 0 |
| `python3 _build/legal_gate.py check --no-queue` | 0 HOLD_REVIEW |
| Consent Playwright local | Pass (0 tracking before consent / after reject; GPC reject) |
| Consent Playwright live | Fail — live-only (expected) |
| axe-core `/`, `/ships/icon-of-the-seas/`, `/privacy/` | **no finding** (0 violations) after restore |
| Legal pages + internal links | **no finding** (0 broken) |
| `license-manifest.csv` | Updated for facts-with-credit |

## Unresolved / owners

1. **Counsel** — optional review of CM ToU commercial clause vs factual restatement (facts remain up per owner).  
2. **Joshua** — deploy approval; reconcile live Pages + PR #13.  
3. **Joshua** — AI image receipts; certified CMP before personalised EEA ads.  
4. **Qualified engineer** — manual WCAG beyond axe.
