#!/usr/bin/env python3
"""Which Cabin static site builder. Run from repo root.
  python3 _build/build.py            # PREVIEW build for https://joshuaofisrael.github.io/whichcabin/ (noindex, /whichcabin prefix, no beacon, no CNAME)
  python3 _build/build.py --launch   # LAUNCH build for https://whichcabin.com/ (indexable, root paths, CF beacon, GA4 after consent, CNAME file)
Then: python3 _build/check.py [--launch] && python3 _build/legal_gate.py check
check.py --launch fails while GA4_ID is empty, or if any page lacks the Cloudflare beacon or the GA4 loader.
"""
import os, sys, json, html, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ships import SHIPS, LINES, SHIP_EXTRA, SHIP_FAQS
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = "--launch" in sys.argv
# Optional hold for protected CruiseMapper *expression* only (default OFF after 1 Jan 2027 owner policy).
# Public deck/cabin facts stay up with source credit. Set LEGAL_HOLD_CRUISEMAPPER=true only to withhold maps again.
# Archive copy: _legal_hold/cruisemapper/decks.json
LEGAL_HOLD_CRUISEMAPPER = os.environ.get("LEGAL_HOLD_CRUISEMAPPER", "false").lower() == "true"
HOLD_ASOF = "2027-01-01"; HOLD_ASOF_H = "1 Jan 2027"
POLICY_FACTS = "2027-01-01"; POLICY_FACTS_H = "1 Jan 2027"
BASE_URL = "https://whichcabin.com/"                 # canonical everywhere, in both modes
SITE_URL = BASE_URL if LAUNCH else "https://joshuaofisrael.github.io/whichcabin/"
PREFIX = "" if LAUNCH else "/whichcabin"
BRAND = "Which Cabin"
TODAY = "2026-11-15"; TODAY_H = "15 Nov 2026"
ADDED = "2026-11-16"  # ships added after the 15 Nov 2026 set
ADDED2 = "2026-11-18"  # second ship batch (Mariner and Adventure of the Seas): bump lastmod only on pages whose listing actually changed
ADDED3 = "2026-11-19"  # AdSense readiness, Freedom refresh, Mariner/Adventure differentiation
ADDED4 = "2026-11-20"  # Celebration and Jubilee re-check; Freedom/Mariner split; Virgin and Disney hubs
ADDED5 = "2026-11-22"  # article thumbnails and new guides held for images
ADSENSE_PUB = "ca-pub-5681559774142917"
MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
def humandate(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m)]} {y}"
def join_names(names):
    names = list(names)
    if len(names) < 2: return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]
INDEXNOW_KEY = "6d99be0a8662d09dadd3f19d2857201e"
CF_BEACON_TOKEN = "eac63f2b5dbc4539a2d95249baab6472"  # shared JI Ventures Analytics 2 token (requestHost match), same as Coaster Map. Launch build only.
GA4_ID = "G-HSNXLPKVXV"  # Owner pastes a GA4 measurement id (G-XXXXXXXXXX) before launch. Empty string until then. check.py --launch fails while this is empty.
FORM_ENDPOINT = "https://formsubmit.co/4497ee41a1200e746e967998473d21da"
LEGAL_LINE = "© 2026 Joshua Israel Ventures LLC. All rights reserved. Which Cabin is a trade name of Joshua Israel Ventures LLC, a Florida limited liability company."
E = html.escape
_DECKS_BUILD = os.path.join(ROOT, "_build", "decks.json")
_DECKS_HOLD = os.path.join(ROOT, "_legal_hold", "cruisemapper", "decks.json")
_DECKS_PATH = _DECKS_BUILD if os.path.isfile(_DECKS_BUILD) else _DECKS_HOLD
DECKS = {} if LEGAL_HOLD_CRUISEMAPPER else json.load(open(_DECKS_PATH, encoding="utf-8"))
PAGES = []
_GUIDE_SKIP = set()
CDC = ("CDC Yellow Book: Motion Sickness", "https://www.cdc.gov/yellow-book/hcp/travel-air-sea/motion-sickness.html")
CM_TERMS = ("CruiseMapper Terms of Use", "https://www.cruisemapper.com/terms-of-use")
CM_CREDIT = ("CruiseMapper deck plans (deck-by-deck listing; facts credited, not copied as article text)", "https://www.cruisemapper.com/deckplans")

def u(path): return PREFIX + path
def url(path): return BASE_URL + path.lstrip("/")
def write(path, content):
    fp = os.path.join(ROOT, path.lstrip("/"))
    if path.endswith("/"): fp = os.path.join(fp, "index.html")
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, "w").write(content)

LOGO = '<svg width="34" height="34" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect width="64" height="64" rx="14" fill="#0b3954"/><circle cx="32" cy="30" r="17" fill="#e6f4f1" stroke="#ffb347" stroke-width="5"/><path d="M17 33 q7.5-6 15 0 t15 0 v6 a17 17 0 0 1-30 0z" fill="#087e8b"/><rect x="12" y="50" width="40" height="5" rx="2.5" fill="#ffb347"/></svg>'
NAV = [("/", "Home"), ("/ships/", "Ships"), ("/lines/", "Cruise lines"), ("/guides/how-to-choose-a-cruise-cabin/", "How to choose"), ("/guides/quietest-cruise-cabins/", "Quietest decks")]

def clip(d, n=155):
    d = re.sub(r"\s+", " ", d).strip()
    if len(d) <= n: return d
    c = d[:n]
    i = max(c.rfind(". "), c.rfind("? "))
    if i >= 80: return c[:i + 1]
    sp = c.rfind(" ")
    return (c[:sp] if sp > 40 else c).rstrip(",;:") + "."

def org_ld():
    return {"@type": "Organization", "name": BRAND, "url": BASE_URL, "logo": {"@type": "ImageObject", "url": url("/logo.png")}}
def article_ld(headline, path, modified, published=None, image=None):
    d={"@context": "https://schema.org", "@type": "Article", "headline": headline, "dateModified": modified, "datePublished": published or modified,
            "author": {"@type": "Organization", "name": BRAND, "url": BASE_URL}, "publisher": org_ld(), "mainEntityOfPage": url(path)}
    if image:
        d["image"]=url(image)
    return d
def faq_ld(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
def faq_block(faqs):
    return '<section class="faq" aria-labelledby="faq-h"><h2 id="faq-h">Frequently asked questions</h2>' + "".join(
        f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in faqs) + "</section>"
GUIDE_LINKS = [
    ("/guides/how-to-choose-a-cruise-cabin/", "How to choose a cruise cabin"),
    ("/guides/quietest-cruise-cabins/", "Quietest cabin decks"),
    ("/guides/best-cabin-for-seasickness/", "Best cabin for seasickness"),
    ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid"),
    ("/guides/connecting-cruise-cabins/", "Connecting cruise cabins"),
    ("/guides/hump-cabins/", "What a hump cabin is"),
    ("/guides/guarantee-cabins/", "What a guarantee cabin gives up"),
    ("/guides/cabins-for-five/", "Cabins that sleep five"),
]
def related(path, extra=()):
    seen, items = set(), []
    for p, n in list(extra) + GUIDE_LINKS + [("/ships/", "All ships"), ("/lines/", "Cruise lines")]:
        if p == path or p in seen: continue
        seen.add(p); items.append((p, n))
    return '<p class="related"><strong>Related:</strong> ' + " · ".join(f'<a href="{u(p)}">{E(n)}</a>' for p, n in items) + "</p>"
def next_reads(path, items, heading="Keep reading"):
    """3-4 closely related next-read links. items: (path, title, blurb). No ad-like styling."""
    out = []
    thumbs = [
        "/assets/cruise-cabin-keycard-door.jpg",
        "/assets/cruise-hump-cabin.jpg",
        "/assets/connecting-cruise-cabins.jpg",
        "/assets/cabins-for-five.jpg",
    ]
    ti = 0
    for p, title, blurb in items:
        if p == path: continue
        th = thumbs[ti % len(thumbs)]; ti += 1
        out.append(
            f'<li><a class="nr-thumb" href="{u("/image-policy/")}"><img src="{u(th)}" width="320" height="180" alt="" loading="lazy" decoding="async"></a>'
            f'<span class="img-credit"><a href="{u("/image-policy/")}">Image policy</a></span>'
            f'<a href="{u(p)}"><strong>{E(title)}</strong></a><span>{E(blurb)}</span></li>'
        )
        if len(out) >= 4: break
    if not out: return ""
    return f'<aside class="nextreads" aria-label="{E(heading)}"><h2>{E(heading)}</h2><ul>{"".join(out)}</ul></aside>'
def compare_box(s):
    """Lookup-page 'check another ship' box: sisters + line hub + ships index."""
    L = LINES[s["line"]]
    opts = []
    for slug in s.get("sister") or []:
        o = ship_by(slug)
        if o: opts.append(f'<a href="{u(ship_path(o))}">{E(o["name"])}</a>')
    opts.append(f'<a href="{u("/lines/" + s["line"] + "/")}">All {E(L["short"])} ships</a>')
    opts.append(f'<a href="{u("/ships/")}">Every ship we cover</a>')
    return ('<aside class="compare" aria-label="Check another ship"><h2>Check another ship</h2>'
            f'<p>Compare {E(s["name"])} with a sister ship, or open the {E(L["short"])} hub.</p>'
            f'<p class="compare-links">{" · ".join(opts)}</p></aside>')
def _ship_read_items(s):
    L = LINES[s["line"]]
    items = [
        (f'/lines/{s["line"]}/', f'{L["short"]} cabin guides', f'Quiet decks and the deck under the pool on every {L["short"]} ship we cover.'),
        ("/guides/quietest-cruise-cabins/", "Quietest cabin decks", "Sandwiched cabin decks on every ship in one table."),
        ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid", "Under the pool, over nightlife, connecting doors and partial views."),
        ("/guides/how-to-choose-a-cruise-cabin/", "How to choose a cabin", "Deck first, then position on the deck, then room type."),
    ]
    for slug in (s.get("sister") or [])[:1]:
        o = ship_by(slug)
        if o:
            items.insert(0, (ship_path(o), f'Which cabin on {o["name"]}', f'Sister ship: same class, its own deck noise map.'))
            break
    return items
def ga4_head():
    if not LAUNCH: return ""
    # Consent Mode v2 defaults are denied. gtag.js is not fetched until consent.js runs after Accept.
    return ("<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
            "gtag('consent','default',{'ad_storage':'denied','ad_user_data':'denied','ad_personalization':'denied',"
            "'analytics_storage':'denied','functionality_storage':'denied','personalization_storage':'denied',"
            "'security_storage':'granted','wait_for_update':500});</script>"
            f'<script id="ga4-loader" type="text/plain" data-ga4-id="{E(GA4_ID)}" data-src="https://www.googletagmanager.com/gtag/js?id={E(GA4_ID)}"></script>')
def adsense_head():
    return ""  # AdSense detached 21 Nov 2026 until the account is approved (see seo-central/site-seo-rules.md). Do not re-add.
    if not LAUNCH: return ""
    # Head script + account meta for AdSense readiness; no ad units on the page.
    return (f'<meta name="google-adsense-account" content="{E(ADSENSE_PUB)}">'
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={E(ADSENSE_PUB)}" crossorigin="anonymous"></script>')
def consent_banner():
    return f'''<div id="consent-banner" class="consent" hidden role="region" aria-label="Cookie settings"><p>Cloudflare Web Analytics does not use cookies. Google Analytics 4 and advertising tags do not load until you accept. Reject is equally available. Global Privacy Control (Sec-GPC) is treated as reject. <a href="{u('/privacy/')}">Privacy</a></p><div class="btnrow"><button type="button" class="btn" id="consent-accept">Accept</button><button type="button" class="btn alt" id="consent-reject">Reject</button></div></div>'''

# AdSense low-value-content fix (20 Nov 2026): paths listed in _build/thin-noindex.txt
# get noindex,follow and stay out of the sitemap until they have real unique substance.
_THIN_NOINDEX = set()
try:
    import os as _os
    with open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "thin-noindex.txt"), encoding="utf-8") as _fh:
        _THIN_NOINDEX = {l.strip().strip("/") for l in _fh if l.strip() and not l.startswith("#")}
except FileNotFoundError:
    pass


def _is_thin(path):
    return str(path).strip("/") in _THIN_NOINDEX


def page(path, title, desc, body, jsonld=None, crumbs=None, noindex=False, legal=False, modified=TODAY, og_type="website", og_image=None):
    if _is_thin(path):
        noindex = True
    if len(title) >= 60: raise SystemExit(f"title {len(title)} chars: {title}")
    desc = clip(desc)
    if len(desc) > 160: raise SystemExit(f"desc {len(desc)} chars: {desc}")
    canon = url(path)
    if not noindex: PAGES.append((path, modified))
    ld = []
    if path == "/":
        ld.append({"@context": "https://schema.org", "@type": "WebSite", "name": BRAND, "url": BASE_URL,
                   "publisher": {"@type": "Organization", "name": BRAND, "url": BASE_URL, "logo": url("/logo.png")}})
    if crumbs:
        ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": url(p)} for i, (p, n) in enumerate(crumbs)]})
    if jsonld: ld += jsonld if isinstance(jsonld, list) else [jsonld]
    ldh = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    nav = "".join(f'<a href="{u(p)}"' + (' aria-current="page"' if p == path else "") + f'>{n}</a>' for p, n in NAV)
    bc = ""
    if crumbs:
        bc = '<nav class="crumbs" aria-label="Breadcrumb"><ol>' + "".join(
            (f'<li><a href="{u(p)}">{E(n)}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{E(n)}</li>') for i, (p, n) in enumerate(crumbs)) + "</ol></nav>"
    robots = "noindex, follow" if (noindex or not LAUNCH) else "index, follow, max-image-preview:large"
    beacon = (f"<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{\"token\": \"{CF_BEACON_TOKEN}\"}}'></script><!-- End Cloudflare Web Analytics -->") if LAUNCH else "<!-- cf-beacon: added by launch build -->"
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">
<meta name="robots" content="{robots}">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{BRAND}"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}"><meta property="og:image" content="{url(og_image or '/og.png')}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{u('/favicon.svg')}" type="image/svg+xml"><link rel="stylesheet" href="{u('/assets/style.css')}?v=3">{ga4_head()}{adsense_head()}{ldh}
</head><body><a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap"><a class="brand" href="{u('/')}">{LOGO}<span>{BRAND}</span></a><nav class="main" aria-label="Main">{nav}</nav></div></header>
<main id="main" class="wrap">{bc}{body}<!-- ad-slot: below-content (reserved; no ad code) --></main>
<footer class="site"><div class="wrap"><p class="fbrand"><strong>{BRAND}</strong>: which cabin and deck to ask for on the biggest cruise ships, worked out from published deck-by-deck listings. Independent and not affiliated with any cruise line. Layouts change, so always check the line's current deck plan before you book.</p>
<p class="flinks"><a href="{u('/about/')}">About</a> | <a href="{u('/contact/')}">Contact</a> | <a href="{u('/privacy/')}">Privacy</a> | <a href="{u('/terms/')}">Terms of use</a> | <a href="{u('/disclaimer/')}">Disclaimer</a> | <a href="{u('/copyright/')}">Copyright and DMCA</a> | <a href="{u('/ad-disclosure/')}">Advertising disclosure</a> | <a href="{u('/image-policy/')}">Image policy</a> | <a href="{u('/methodology/')}">Sources and methods</a> | <a href="{u('/privacy/')}" id="cookie-settings">Cookie settings</a></p>
{f'<p class="legal-line">{LEGAL_LINE}</p>' if legal else ''}</div></footer>
{consent_banner()}
<script src="{u('/assets/site.js')}?v=1" defer></script><script src="{u('/assets/consent.js')}?v=4" defer></script>{beacon}
</body></html>'''

def link(s): return f'<a href="{s[1]}" rel="nofollow noopener" target="_blank">{E(s[0])}</a>'

# ---------- deck analysis (from CruiseMapper deck labels, which summarise each line's official deck plan) ----------
CABIN_RX = re.compile(r"^(Cabins|Suites?|Studios(\d*| Lower| Upper)?|The Haven(\d*| Lower| Upper)?|Haven\d*|Tower Suite\d*|Loft Suites?\d*|Suite Class\d*|Edge Villas|Iconic Suites|Duplex Suites\d*|Yacht Club Cabins)$")
NEUTRAL_RX = re.compile(r"^(Bridge|Hospital|Crew|Crew Cabins|Tendering|Topdeck|Aerial View)$")
# "Sky" alone is a deck name on some ships (Celebrity's Sky deck). Activity names are listed in full.
ABOVE_RX = re.compile(r"Pool|Lido|Sundeck|Sports|Water|Slide|FlowRider|Golf|Speedway|Racetrack|Ropes|Rollglider|Coaster|Park19|Adventure Trail|Cliffhanger|Spiral|Abyss|Thrill Island|Chill Island|AquaDome|Dome|Sanctuary|SkyDeck|SkyRide|SkyCourse|SkyZone|Skydeck|Serenity|Marketplace|Buffet|Gym|Fitness|Helideck|Rooftop|Retreat|Sea View Terrace|Luminae|Solarium|SeaPlex|NorthStar|RipCord|Vibe Beach Club|Kids|Teens|Splashaway|Magic Carpet", re.I)
NIGHT_RX = re.compile(r"Theater|Music Hall|Casino|Entertainment|Lounge|Promenade|Boardwalk|Central Park|Havana|Studio B|Ice|Absolute Zero|Shops|Plaza|Fiesta|Gala|Cinemas|Lobby|Gateway|Currents|French Quarter|La Piazza|The Shores|Eden|Surfside|Observation|Top Sail|Adults|Wonderland|Family Harbor|Dining|Restaurant|Spa|Enchanted Garden|Sheehan|Crows Nest|Izumi", re.I)
def tokens(label):
    t = [x.strip() for x in label.split("-") if x.strip()]
    return [re.sub(r"\d+$", "", x).strip() if re.search(r"[A-Za-z]\d$", x) else x for x in t]
# Deck names that contain a venue word but are not themselves a venue.
DECK_NAME = {"Upper Promenade", "Lower Promenade"}
def classify(label):
    t = tokens(label)
    cab = [x for x in t if CABIN_RX.match(x)]
    ven = [x for x in t if x not in DECK_NAME and not CABIN_RX.match(x) and not NEUTRAL_RX.match(x) and (ABOVE_RX.search(x) or NIGHT_RX.search(x))]
    return cab, ven, t
def nice(label): return " · ".join(dict.fromkeys(tokens(label)))
def analyse(s):
    if LEGAL_HOLD_CRUISEMAPPER:
        raise RuntimeError("analyse() blocked while LEGAL_HOLD_CRUISEMAPPER is true")
    ds = DECKS[s["cm"]]["decks"]
    out = []
    for i, d in enumerate(ds):
        cab, ven, t = classify(d["label"])
        up = ds[i + 1] if i + 1 < len(ds) else None
        dn = ds[i - 1] if i > 0 else None
        r = dict(num=str(int(d["deck"])) if d["deck"].isdigit() else d["deck"], label=nice(d["label"]), url=d["url"], cabin=bool(cab), venues=ven, reasons=[], above=[], below=[])
        if cab:
            if up:
                uc, uv, _ = classify(up["label"])
                r["above"] = uv
                if uv: r["reasons"].append(f'below deck {int(up["deck"])} ({", ".join(dict.fromkeys(uv))})')
            if dn:
                dc, dv, _ = classify(dn["label"])
                nv = [x for x in dv if NIGHT_RX.search(x) or ABOVE_RX.search(x)]
                r["below"] = nv
                if nv: r["reasons"].append(f'above deck {int(dn["deck"])} ({", ".join(dict.fromkeys(nv))})')
            if ven: r["reasons"].insert(0, f'shares the deck with {", ".join(dict.fromkeys(ven))}')
            r["status"] = "quiet" if not r["reasons"] else "check"
            r["suite_only"] = all(not x.startswith("Cabins") for x in cab)
        else:
            r["status"] = "public"; r["suite_only"] = False
        out.append(r)
    return out
def rng(nums):
    nums = [int(n) for n in nums]
    if not nums: return ""
    parts, start, prev = [], nums[0], nums[0]
    for n in nums[1:] + [None]:
        if n is not None and n == prev + 1: prev = n; continue
        parts.append(f"{start}" if start == prev else f"{start} to {prev}")
        if n is not None: start = prev = n
    return ", ".join(parts)
def decks_word(nums): return ("deck " if len(nums) == 1 else "decks ") + rng(nums)

def ship_by(slug): return next(x for x in SHIPS if x["slug"] == slug)
def ship_path(s): return f'/ships/{s["slug"]}/'

def deck_chart(A, s):
    rows = []
    for r in reversed(A):
        lab = {"quiet": "Quiet cabin deck", "check": "Cabins: check above and below", "public": "Public deck (no regular cabins)"}[r["status"]]
        why = ("; " + "; ".join(r["reasons"])) if r["reasons"] else ""
        rows.append(f'<li class="deck {r["status"]}"><span class="dnum">Deck {E(r["num"])}</span><span class="dlab">{E(r["label"])}</span><span class="dtag">{lab}{E(why)}</span></li>')
    return ('<figure class="deckmap" aria-labelledby="dm-cap"><figcaption id="dm-cap"><strong>' + E(s["name"]) + ' deck noise map</strong>, top deck first. Our own diagram, built from deck-by-deck listings of the ship\'s layout (sources below). Green: cabin decks with cabins above and below. Amber: cabin decks that share space with, or sit next to, public venues. Grey: public decks.</figcaption>'
            '<ol class="decks">' + "".join(rows) + '</ol></figure>')

def ship_page_held(s):
    """Ship page without CruiseMapper-derived deck labels: official plan link + independently sourced facts only."""
    L = LINES[s["line"]]; path = ship_path(s)
    chk = s.get("checked", TODAY); chk_h = humandate(chk)
    published = s.get("published", chk)
    facts = s["facts"]; fr = []
    for k, lab in (("cls", "Ship class"), ("builder", "Builder"), ("service", "Entered service"), ("gt", "Gross tonnage"), ("guests", "Guest capacity")):
        if facts.get(k): fr.append(f'<tr><th scope="row">{lab}</th><td>{E(facts[k])}</td></tr>')
    fr.append(f'<tr><th scope="row">Deck / cabin data timestamp</th><td>Facts last checked {E(chk_h)}. CruiseMapper-derived deck listing held {E(HOLD_ASOF_H)} (not displayed).</td></tr>')
    fr.append(f'<tr><th scope="row">Official deck plan</th><td><a href="{E(s["official"])}" rel="nofollow noopener" target="_blank">{E(L["short"])} published deck plans</a> (linked, not copied)</td></tr>')
    wiki = (f'Wikipedia: {s["name"]}' if s["slug"] != "msc-world-america" else "Wikipedia: World-class cruise ship", f'https://en.wikipedia.org/wiki/{s["wiki"]}')
    fsrc = facts.get("src") or wiki
    srcs = [(f'{L["name"]}: official {s["name"]} deck plans', s["official"]), fsrc]
    if fsrc is not wiki: srcs.append(wiki)
    srcs.append(CDC); srcs.append(CM_TERMS)
    safe_extra = []
    for t, b in SHIP_EXTRA.get(s["slug"], []):
        blob = (t + " " + b).lower()
        if "cruisemapper" in blob or "deck labels" in blob or "deck-by-deck" in blob or "deck index" in blob:
            continue
        safe_extra.append((t, b))
    faqs = []
    for q, a in SHIP_FAQS.get(s["slug"], []):
        if "cruisemapper" in (q + a).lower() or "deck labels" in (q + a).lower():
            continue
        faqs.append((q, a))
    faqs += [
        (f'Where can I see the deck plan for {s["name"]}?',
         f'Use the cruise line\'s published deck plan: {s["official"]}. Which Cabin links that plan and does not republish CruiseMapper deck listings while commercial rights are unverified.'),
        (f'Which cabin is best on {s["name"]} for seasickness?',
         'As a general rule, book midship on a lower passenger deck with a window or balcony so you can see the horizon. Confirm the exact cabin on the line\'s current deck plan. See the CDC Yellow Book chapter on motion sickness.'),
        (f'Why is the deck noise map missing on {s["name"]}?',
         f'The previous deck-by-deck noise map used CruiseMapper deck labels. Those outputs are held as of {HOLD_ASOF_H} because no written commercial licence was found. The page URL stays live; the held content is withheld, not deleted.'),
    ]
    sis = "".join(f'<li><a href="{u(ship_path(ship_by(x)))}">{E(ship_by(x)["name"])}</a></li>' for x in s["sister"])
    hero = hero_figure("cruise-cabin-keycard-door.jpg", "A cruise cabin door and keycard lock in ordinary corridor light, no people and no logos")
    extra_html = "".join(f"<h3>{E(t)}</h3><p>{E(b)}</p>" for t, b in safe_extra)
    if extra_html:
        extra_html = f'<h2>What is different on {E(s["name"])}</h2>{extra_html}'
    title = f'Which Cabin to Book on {s["name"]}'
    desc = f'Which cabin to book on {s["name"]}: official deck plan link, ship facts with timestamps, and general cabin planning tips. Deck noise map held pending rights review.'
    hold = f'''<aside class="legal-hold" role="note" aria-labelledby="hold-h"><h2 id="hold-h">Deck noise map held</h2>
<p>As of {E(HOLD_ASOF_H)}, deck-by-deck noise maps and quiet-deck lists derived from CruiseMapper listings are withheld on this page. No written commercial rights to republish that material were found in this repository. CruiseMapper terms checked {E(HOLD_ASOF_H)}: {link(CM_TERMS)}.</p>
<p>Use the line\'s own published deck plan (linked below). Do not treat prior Which Cabin deck labels as independently sourced while this hold is on.</p></aside>'''
    body = f'''<article class="prose wide"><h1>Which cabin to book on {E(s["name"])}</h1>
{hero}
<p class="sub">{E(" · ".join([L["name"]] + ([facts["cls"]] if facts.get("cls") else []) + [f"facts checked {chk_h}", f"deck data held {HOLD_ASOF_H}"]))}</p>
<div class="answer"><p><strong>Quick answer</strong></p><ul>
<li><strong>Primary source:</strong> open the <a href="{E(s["official"])}" rel="nofollow noopener" target="_blank">official {E(L["short"])} deck plan for {E(s["name"])}</a> and pick a cabin there.</li>
<li><strong>Light sleepers:</strong> prefer a cabin with cabins (not pools, theatres or nightlife) immediately above and below, midship and away from elevators — verify neighbours on the official plan.</li>
<li><strong>Seasickness:</strong> prefer midship on a lower passenger deck with a horizon view (CDC motion-sickness guidance).</li>
</ul></div>
{hold}
<p>{E(s["name"])} facts below come from cited Wikipedia or line pages. Deck layout detail that previously came from CruiseMapper is not shown. Layouts change after refits; always confirm on the line\'s current plan before booking.</p>
{extra_html}
<h2>General cabins to think twice about</h2><ul>
<li><strong>Under pool, sports or buffet decks</strong> — early overhead noise. Confirm on the official plan.</li>
<li><strong>Over theatres, casinos, promenades or nightlife</strong> — late noise. Confirm on the official plan.</li>
<li><strong>Lowest forward cabins</strong> — thrusters and anchor gear can be loud when docking.</li>
<li><strong>Beside elevators, stairs or service doors</strong> — more foot traffic.</li>
<li><strong>Partial or obstructed view categories</strong> — read the line\'s category name before paying for a view.</li>
</ul>
<h2>{E(s["name"])} at a glance</h2><div class="tablewrap"><table class="stats"><tbody>{"".join(fr)}</tbody></table></div>
<p class="note">Ship facts from {link(fsrc)}. Cabin and deck layout: link only to {E(L["short"])}\'s published deck plan (not copied). CruiseMapper-derived listing held {E(HOLD_ASOF_H)}.</p>
{('<h2>Sister ships</h2><ul class="cols">' + sis + '</ul>') if sis else ''}
<section class="faq" aria-labelledby="faq-h"><h2 id="faq-h">Frequently asked questions</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in faqs)}</section>
<section class="sources" aria-labelledby="src-h"><h2 id="src-h">Sources</h2><ul>{"".join(f"<li>{link(x)}</li>" for x in srcs)}</ul>
<p class="note">Facts retrieved/checked {chk_h}. Deck-label dataset held {HOLD_ASOF_H}. Which Cabin is not affiliated with {E(L["name"])}. See <a href="{u('/methodology/')}">how we build these pages</a>.</p></section>
{related(path, [(f'/lines/{s["line"]}/', f'All {L["short"]} ships')])}</article>'''
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": f'Which cabin to book on {s["name"]}', "dateModified": HOLD_ASOF, "datePublished": published,
           "author": {"@type": "Organization", "name": BRAND, "url": BASE_URL}, "publisher": {"@type": "Organization", "name": BRAND, "url": BASE_URL, "logo": {"@type": "ImageObject", "url": url("/logo.png")}},
           "mainEntityOfPage": url(path), "about": {"@type": "Thing", "name": s["name"]}},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}]
    write(path, page(path, title, desc, body, ld, [("/", "Home"), ("/ships/", "Ships"), ("/lines/" + s["line"] + "/", L["short"]), (path, s["name"])], modified=HOLD_ASOF, og_type="article"))
    s["_quiet"] = []; s["_cab"] = []; s["_pool"] = []


def ship_page(s):
    if LEGAL_HOLD_CRUISEMAPPER:
        return ship_page_held(s)
    A = analyse(s); L = LINES[s["line"]]; path = ship_path(s)
    chk = s.get("checked", TODAY); chk_h = humandate(chk)
    published = s.get("published", chk)
    cab = [r for r in A if r["cabin"]]; quiet = [r for r in cab if r["status"] == "quiet"]
    POOLY = re.compile(r"Pool|Lido|Sundeck|Sports|Water|Slide|Speedway|Racetrack|Coaster|Dome|Marketplace|Buffet|FlowRider|Golf|Thrill|Chill|Serenity|Sanctuary|Ropes|Rollglider|Park19|Adventure|Cliffhanger|Spiral|Abyss|Solarium|SeaPlex|NorthStar|RipCord|SkyRide|SkyCourse|SkyZone|Vibe Beach Club", re.I)
    under_pool = [r for r in cab if any(POOLY.search(x) for x in r["above"])]
    over_night = [r for r in cab if any(re.search(r"Theater|Music Hall|Casino|Entertainment|Lounge|Promenade|Boardwalk|Havana|Ice|Absolute Zero|Shops|Plaza|Fiesta|Cinemas|Dining|Restaurant|Eden|Gateway|Currents|Lobby", x, re.I) for x in r["below"])]
    shared = [r for r in cab if r["venues"]]
    regular = [r for r in cab if not r["suite_only"]]
    low = regular[:2]
    qn = [r["num"] for r in quiet]
    mid = quiet[len(quiet) // 2]["num"] if quiet else None
    title = f'Which Cabin to Book on {s["name"]}'
    if quiet:
        desc = f'Which cabin to book on {s["name"]}: quiet decks {rng(qn)}. Low and midship if you get seasick. Avoid decks under pools or over nightlife.'
    else:
        desc = f'Which cabin to book on {s["name"]}: deck noise map, seasickness cabins, and which decks to avoid.'
    qa = []
    if quiet: qa.append(f'<li><strong>Light sleepers:</strong> {decks_word(qn)}. These cabin decks have cabins directly above and below.</li>')
    else: qa.append('<li><strong>Light sleepers:</strong> every cabin deck on this ship touches a public area somewhere, so check the line\'s deck plan for what is directly above and below your cabin number.</li>')
    if low: qa.append(f'<li><strong>Seasickness:</strong> a midship cabin on the lowest cabin decks ({decks_word([r["num"] for r in low])}), away from the bow.</li>')
    if under_pool: qa.append(f'<li><strong>Think twice:</strong> {decks_word([r["num"] for r in under_pool])} (directly under pool, sports or buffet areas)' + (f' and {decks_word([r["num"] for r in over_night if r not in under_pool])} (over bars, shops or entertainment)' if [r for r in over_night if r not in under_pool] else "") + '.</li>')
    elif over_night: qa.append(f'<li><strong>Think twice:</strong> {decks_word([r["num"] for r in over_night])} (over bars, shops or entertainment).</li>')
    notes = "".join(f'<h3>{E(t)}</h3><p>{E(b)}</p>' for t, b in s["notes"])
    avoid = []
    for r in under_pool: avoid.append(f'<li><strong>Deck {r["num"]}</strong> sits directly below {E(", ".join(dict.fromkeys(x for x in r["above"] if POOLY.search(x))))}. Expect deck chairs, set-up and activity overhead from early morning.</li>')
    for r in over_night:
        if r in under_pool: continue
        avoid.append(f'<li><strong>Deck {r["num"]}</strong> sits directly above {E(", ".join(dict.fromkeys(r["below"])))}, which can stay busy late.</li>')
    for r in shared:
        if r in under_pool or r in over_night: continue
        avoid.append(f'<li><strong>Deck {r["num"]}</strong> shares the deck with {E(", ".join(dict.fromkeys(r["venues"])))}. Cabins at the other end of the deck are usually quieter; check where the venue is.</li>')
    avoid += ['<li><strong>Lowest forward cabins</strong> are closest to the bow thrusters and anchor gear, which can be loud when the ship docks or anchors early in the morning.</li>',
              '<li><strong>Cabins next to service areas, elevators or stair landings</strong> get more foot traffic and door noise. On the deck plan, look for unlabelled blocks (crew and service rooms) beside a cabin.</li>',
              '<li><strong>Partial or obstructed view categories</strong> usually mean lifeboats or structure in the way. The line labels these on its deck plan, so read the category name before you pay for a view.</li>']
    facts = s["facts"]; fr = []
    for k, lab in (("cls", "Ship class"), ("builder", "Builder"), ("service", "Entered service"), ("gt", "Gross tonnage"), ("guests", "Guest capacity")):
        if facts.get(k): fr.append(f'<tr><th scope="row">{lab}</th><td>{E(facts[k])}</td></tr>')
    fr.append(f'<tr><th scope="row">Cabin decks</th><td>{E(rng([r["num"] for r in cab]))}</td></tr>')
    fr.append(f'<tr><th scope="row">Quiet cabin decks (our analysis)</th><td>{E(rng(qn)) or "None fully enclosed by cabin decks"}</td></tr>')
    fr.append(f'<tr><th scope="row">Deck / cabin data timestamp</th><td>Deck listing and ship facts checked {E(chk_h)}. Confirm on the line\'s current plan before booking.</td></tr>')
    wiki = (f'Wikipedia: {s["name"]}' if s["slug"] != "msc-world-america" else "Wikipedia: World-class cruise ship", f'https://en.wikipedia.org/wiki/{s["wiki"]}')
    fsrc = facts.get("src") or wiki
    faqs = []
    faqs.append((f'What is the best deck to stay on {s["name"]}?', (f'For a quiet night, pick a cabin on {decks_word(qn)}, which have cabin decks directly above and below. ' + (f'Deck {mid} is in the middle of that quiet block. ' if mid else "") if quiet else 'Every cabin deck touches a public area somewhere, so choose a cabin whose number is well away from the venues listed on that deck. ') + 'Midship cabins move least in rough seas.'))
    if under_pool or over_night: faqs.append((f'Which decks should I avoid on {s["name"]}?', ("Avoid " + decks_word([r["num"] for r in under_pool]) + " if you dislike noise overhead, because " + ("it sits" if len(under_pool) == 1 else "they sit") + " directly under pool, sports or buffet areas. " if under_pool else "") + ("Light sleepers should also think twice about " + decks_word([r["num"] for r in over_night if r not in under_pool]) + (", which sits" if len([r for r in over_night if r not in under_pool]) == 1 else ", which sit") + " above bars, shops or entertainment venues." if [r for r in over_night if r not in under_pool] else "")))
    if low: faqs.append((f'Where is the best cabin on {s["name"]} for seasickness?', f'Book a midship cabin on the lowest cabin decks ({decks_word([r["num"] for r in low])}). The CDC advises avoiding the parts of a ship with the most motion, such as the bow, and getting a view of the horizon helps, so an oceanview or balcony cabin low and midship is the ideal combination.'))
    faqs.append((f'How many decks have cabins on {s["name"]}?', f'{len(cab)} decks have passenger cabins: {rng([r["num"] for r in cab])}, based on the deck-by-deck listing of the current deck plan. Check the line\'s official deck plan for the exact cabin numbers on each deck.'))
    faqs.append((f'Is a balcony worth it on {s["name"]}?', 'A balcony helps most on scenic or warm-weather itineraries and for anyone prone to seasickness, because a horizon view reduces symptoms. Check the category name first: inward-facing, promenade-view and partial-view balconies cost less but do not give a clear sea view.'))
    faqs = list(SHIP_FAQS.get(s["slug"], [])) + faqs
    sis = "".join(f'<li><a href="{u(ship_path(ship_by(x)))}">{E(ship_by(x)["name"])}</a></li>' for x in s["sister"])
    srcs = [(f'{L["name"]}: official {s["name"]} deck plans', s["official"]), (f'CruiseMapper: {s["name"]} deck plans (deck-by-deck listing)', DECKS[s["cm"]]["index"]), fsrc]
    if fsrc is not wiki: srcs.append(wiki)
    srcs.append(CDC)
    sub_bits = [L["name"]] + ([facts["cls"]] if facts.get("cls") else []) + [f"deck plans checked {chk_h}"]
    engage = s.get("checked") in (ADDED3, ADDED4) or s.get("engage")
    extra_pairs = SHIP_EXTRA.get(s["slug"], [])
    extra_html = "".join(f"<h3>{E(t)}</h3><p>{E(b)}</p>" for t, b in extra_pairs)
    byline_html = ""
    if extra_html:
        prefer = {
            "freedom-of-the-seas": "mariner-of-the-seas",
            "mariner-of-the-seas": "freedom-of-the-seas",
            "carnival-celebration": "carnival-jubilee",
            "carnival-jubilee": "carnival-celebration",
        }
        o = ship_by(prefer.get(s["slug"]) or s["sister"][0])
        sib = f' Compare the noise map with <a href="{u(ship_path(o))}">{E(o["name"])}</a>.'
        fam = f' A party of five is a different question: <a href="{u("/guides/cabins-for-five/")}">which cabin types sleep five or more</a>.' if chk == ADDED5 else ""
        extra_html = (f'<h2>What is different on {E(s["name"])}</h2>{extra_html}'
                      f'<p>The dates above were checked {chk_h}.{sib}{fam} The deck method is the same one in <a href="{u("/guides/quietest-cruise-cabins/")}">quietest cabin decks</a> and <a href="{u("/guides/cruise-cabins-to-avoid/")}">cabins to avoid</a>, and the order of decisions is in <a href="{u("/guides/how-to-choose-a-cruise-cabin/")}">how to choose a cabin</a>.</p>\n')
        byline_html = f'<p class="byline">By the Which Cabin editorial team. Sources and the checked date are at the bottom of the page. <a href="{u("/methodology/")}">How we check a ship</a>.</p>\n'
    mid_reads = next_reads(ship_path(s), _ship_read_items(s), "Keep reading") if engage else ""
    end_reads = next_reads(ship_path(s), _ship_read_items(s), "Next reads") if engage else ""
    compare = compare_box(s) if engage else ""
    related_block = related(path, [(f'/lines/{s["line"]}/', f'All {L["short"]} ships')]) if not engage else ""
    hero = hero_figure("cruise-cabin-keycard-door.jpg", "A cruise cabin door and keycard lock in ordinary corridor light, no people and no logos")
    body = f'''<article class="prose wide"><h1>Which cabin to book on {E(s["name"])}</h1>
{hero}
<p class="sub">{E(" · ".join(sub_bits))}</p>
<div class="answer"><p><strong>Quick answer</strong></p><ul>{"".join(qa)}</ul></div>
{byline_html}<p>{E(s["name"])} has {len(cab)} decks with passenger cabins. Below is our deck noise map, which marks every deck by what is on it and what is directly above and below, followed by ship-specific tips and the cabins to think twice about. It is a planning shortcut: the line's own deck plan is always the final word on any cabin number.</p>
{deck_chart(A, s)}
{compare}
<h2>Best cabins on {E(s["name"])} by traveller</h2>
<ul class="picks">
<li><strong>Light sleepers:</strong> {("cabins on " + decks_word(qn) + ", ideally midship and away from elevators.") if quiet else "a cabin at the far end of a deck from its listed venues."}</li>
<li><strong>Seasickness:</strong> {("midship on " + decks_word([r["num"] for r in low]) + ", with a window or balcony if you can, so you can see the horizon.") if low else "midship and as low as possible."}</li>
<li><strong>Families:</strong> {"decks near the kids' areas (" + decks_word([r["num"] for r in A if any(re.search(r"Kids|Family|Surfside|Splashaway", x) for x in r["venues"])]) + ") save walking, but they are busier." if [r for r in A if any(re.search(r"Kids|Family|Surfside|Splashaway", x) for x in r["venues"])] else "a midship cabin on a quiet deck, close to a bank of elevators."}</li>
<li><strong>Views:</strong> an outward-facing balcony on a quiet deck. Avoid any category the line labels as partial or obstructed view.</li>
<li><strong>Budget:</strong> an interior cabin on a quiet deck gives the best sleep for the money; the deck matters more than the category for noise.</li></ul>
{mid_reads}
{extra_html}<h2>{E(s["name"])} tips</h2>{notes}
<h2>Cabins to think twice about</h2><ul>{"".join(avoid)}</ul>
<h2>{E(s["name"])} at a glance</h2><div class="tablewrap"><table class="stats"><tbody>{"".join(fr)}</tbody></table></div>
<p class="note">Ship facts from {link(fsrc)}. Cabin decks and deck contents from the deck-by-deck listing on CruiseMapper, checked against the {E(L["short"])} deck plan page.</p>
{('<h2>Sister ships</h2><ul class="cols">' + sis + '</ul>') if sis else ''}
<section class="faq" aria-labelledby="faq-h"><h2 id="faq-h">Frequently asked questions</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in faqs)}</section>
<section class="sources" aria-labelledby="src-h"><h2 id="src-h">Sources</h2><ul>{"".join(f"<li>{link(x)}</li>" for x in srcs)}</ul>
<p class="note">Retrieved {chk_h}. Which Cabin is not affiliated with {E(L["name"])}. Deck layouts and cabin categories can change after refits; always confirm on the line's current deck plan before booking. See <a href="{u('/methodology/')}">how we build these pages</a>.</p></section>
{end_reads}{related_block}</article>'''
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": f'Which cabin to book on {s["name"]}', "dateModified": chk, "datePublished": published,
           "author": {"@type": "Organization", "name": BRAND, "url": BASE_URL}, "publisher": {"@type": "Organization", "name": BRAND, "url": BASE_URL, "logo": {"@type": "ImageObject", "url": url("/logo.png")}},
           "mainEntityOfPage": url(path), "about": {"@type": "Thing", "name": s["name"]}},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}]
    write(path, page(path, title, desc, body, ld, [("/", "Home"), ("/ships/", "Ships"), ("/lines/" + s["line"] + "/", L["short"]), (path, s["name"])], modified=chk, og_type="article"))
    s["_quiet"] = qn; s["_cab"] = [r["num"] for r in cab]; s["_pool"] = [r["num"] for r in under_pool]

def ships_index():
    if LEGAL_HOLD_CRUISEMAPPER:
        rows = "".join(
            f'<tr><td><a href="{u(ship_path(s))}">{E(s["name"])}</a></td><td>{E(LINES[s["line"]]["short"])}</td>'
            f'<td>{E(s["facts"].get("cls", ""))}</td><td><a href="{E(s["official"])}" rel="nofollow noopener" target="_blank">Official deck plan</a></td></tr>'
            for s in SHIPS
        )
        faqs = [
            ("Which cabin should I book?", "Open your ship page for facts and the cruise line's official deck plan link. Deck noise maps derived from CruiseMapper are held pending rights review."),
            ("What is a quiet cabin deck?", "A cabin deck with cabin decks directly above and below, and no public venues on that deck. Confirm neighbours on the line's published plan."),
        ]
        body = (
            f'<h1>Cruise ship cabin guides</h1><p class="answer">Pick your ship for independently sourced facts, timestamps and a link to the cruise line\'s own deck plan. '
            f'We cover {len(SHIPS)} of the biggest ships at {E(join_names(L["short"] for L in LINES.values()))}. CruiseMapper-derived noise maps are held as of {E(HOLD_ASOF_H)}.</p>'
            f'<p>Browse by <a href="{u("/lines/")}">cruise line</a>, or read <a href="{u("/guides/how-to-choose-a-cruise-cabin/")}">how to choose a cabin</a>, the '
            f'<a href="{u("/guides/quietest-cruise-cabins/")}">quietest decks</a> hold notice, the <a href="{u("/guides/best-cabin-for-seasickness/")}">best cabin for seasickness</a> and '
            f'<a href="{u("/guides/cruise-cabins-to-avoid/")}">cabins to avoid</a>.</p>'
            f'<div class="tablewrap"><table class="list"><thead><tr><th scope="col">Ship</th><th scope="col">Line</th><th scope="col">Class</th><th scope="col">Official deck plan</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'{faq_block(faqs)}'
        )
        h1 = "Cruise ship cabin guides"
        write("/ships/", page("/ships/", "Which Ship Cabin Should I Book", f"Which cabin should I book? Open one of {len(SHIPS)} ships for official deck plan links and timestamped ship facts.", body, [article_ld(h1, "/ships/", HOLD_ASOF), faq_ld(faqs)], [("/", "Home"), ("/ships/", "Ships")], modified=HOLD_ASOF, og_type="article"))
        return
    rows = "".join(f'<tr><td><a href="{u(ship_path(s))}">{E(s["name"])}</a></td><td>{E(LINES[s["line"]]["short"])}</td><td>{E(s["facts"].get("cls", ""))}</td><td>{E(rng(s["_quiet"])) or "None"}</td></tr>' for s in SHIPS)
    faqs = [
        ("Which cabin should I book?", "Open your ship. Each guide gives a quick answer, a deck noise map, the best cabins by traveller and the decks to think twice about."),
        ("What is a quiet cabin deck?", "A cabin deck with cabin decks directly above and below, and no listed public venues on that deck."),
    ]
    body = f'''<h1>Cruise ship cabin guides</h1><p class="answer">Pick your ship for a deck-by-deck noise map, the best cabins to ask for and the ones to avoid. We cover {len(SHIPS)} of the biggest ships at {E(join_names(L["short"] for L in LINES.values()))}.</p>
<p>Browse by <a href="{u('/lines/')}">cruise line</a>, or read <a href="{u('/guides/how-to-choose-a-cruise-cabin/')}">how to choose a cabin</a>, the <a href="{u('/guides/quietest-cruise-cabins/')}">quietest decks</a>, the <a href="{u('/guides/best-cabin-for-seasickness/')}">best cabin for seasickness</a> and <a href="{u('/guides/cruise-cabins-to-avoid/')}">cabins to avoid</a>.</p>
<div class="tablewrap"><table class="list"><thead><tr><th scope="col">Ship</th><th scope="col">Line</th><th scope="col">Class</th><th scope="col">Quiet cabin decks</th></tr></thead><tbody>{rows}</tbody></table></div>
{faq_block(faqs)}'''
    h1 = "Cruise ship cabin guides"
    write("/ships/", page("/ships/", "Which Ship Cabin Should I Book", f"Which cabin should I book? Open one of {len(SHIPS)} ships for its quiet decks, seasickness cabins and the decks to avoid.", body, [article_ld(h1, "/ships/", ADDED2), faq_ld(faqs)], [("/", "Home"), ("/ships/", "Ships")], modified=ADDED2, og_type="article"))

def _line_compare(k):
    links = [f'<a href="{u("/lines/" + ok + "/")}">{E(L["short"])}</a>' for ok, L in LINES.items() if ok != k][:4]
    links.append(f'<a href="{u("/ships/")}">Every ship</a>')
    return ('<aside class="compare" aria-label="Check another line"><h2>Check another line</h2>'
            '<p>A quiet deck on one line is not a quiet deck on another. Open a different hub, or start from the full ship list.</p>'
            f'<p class="compare-links">{" · ".join(links)}</p></aside>')

def _line_reads(ss):
    items, seen = [], set()
    for s in ss:
        cls = s["facts"].get("cls") or s["name"]
        if cls in seen:
            continue
        seen.add(cls)
        items.append((ship_path(s), f'Which cabin on {s["name"]}', f'{cls}: its own deck noise map, not a copy of the ship beside it.'))
        if len(items) >= 2:
            break
    items += [
        ("/guides/quietest-cruise-cabins/", "Quietest cabin decks", "Sandwiched cabin decks for every ship, this line included."),
        ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid", "Under the pool, over nightlife, and partial views."),
    ]
    return items

def _line_bundle(k):
    """Unique hub copy for lines that were thin templates. Empty for the others."""
    if LEGAL_HOLD_CRUISEMAPPER:
        return "", []
    if k == "virgin":
        html = f'''<h2>Virgin does not sell a normal inside cabin</h2>
<p>Virgin Voyages' own cabins page, checked 20 Nov 2026, names four places to sleep, with sizes, and it does not list a standard inside room. Insider cabins are 105 to 177 square feet for 1 to 4 people, and the description does not mention a sea view. Sea View cabins are 130 to 190 square feet for 1 to 3 people, with a porthole or window seat. Sea Terrace cabins are 185 to 225 square feet for 2 to 4 people, and the page says almost all of them have a hammock on the terrace. RockStar Quarters, the suites, run from 352 to 2,147 square feet for 2 to 4 people. Those ranges are the line's, not ours. A Sea Terrace is the room most passengers are choosing between, and it is already a balcony-style cabin, so the deck matters more than the usual inside-versus-balcony argument.</p>
<h2>One layout across four ships</h2>
<p>Scarlet Lady, Valiant Lady, Resilient Lady and Brilliant Lady are the four Virgin ships on this site. The ship pages list the same builder, Fincantieri, the same 110,000 gross tons and the same 2,770 guests, with service dates of February 2020, March 2022, May 2023 and September 2025. Virgin's <a href="{u("/ships/scarlet-lady/")}">Scarlet Lady</a> page on the line's site, checked 20 Nov 2026, calls that ship the first and mentions a revamp. It does not date the work, so this hub does not pretend the four deck plans have diverged.</p>
<p>The deck-by-deck labels behind our ship pages, checked 16 Nov 2026, put cabins with the spa and a dining room on deck 5. Decks 6 and 7 are the lounge, casino, shops and lobby, with no cabins. Decks 8 to 14 are cabin decks, and the bridge is on deck 14. Deck 15 mixes suites with the lido pools. Decks 16 and 17 are sports, sun and a jogging track. For a light sleeper who is not in a suite, the middle of that cabin run (decks 9 to 13) has cabins above and below. Deck 8 is the first cabin deck over the public rooms. Deck 14 sits under the pool deck. Open <a href="{u("/ships/scarlet-lady/")}">Scarlet Lady</a> for the map, then <a href="{u("/ships/brilliant-lady/")}">Brilliant Lady</a> if you want the newest hull with the same pattern. The <a href="{u("/guides/quietest-cruise-cabins/")}">quietest-decks table</a> lists the sandwiched decks for each.</p>'''
        faqs = [
            ("Does Virgin Voyages have inside cabins?",
             "Virgin's cabins page, checked 20 Nov 2026, lists Insider, Sea View, Sea Terrace and RockStar Quarters. Insider is the category with no sea view in the description, at 105 to 177 square feet. It is not labelled as a windowless inside room of the sort Carnival or Royal Caribbean sell."),
            ("Do Scarlet Lady and Brilliant Lady use the same cabin decks?",
             "On the deck listings checked 16 Nov 2026, yes. Both put public rooms on decks 6 and 7, cabin decks on 8 to 14, and suites with the pools on deck 15. Service dates differ. The deck pattern on our pages does not."),
        ]
        return html, faqs
    if k == "disney":
        html = f'''<h2>Three Disney classes, three different quiet decks</h2>
<p>The seven Disney ships here are not one layout with the name swapped. Wish, Treasure and Destiny are Wish class. Dream and Fantasy are Dream class. Magic and Wonder are the smaller Magic class. The deck notes on each ship page come from that ship's deck-by-deck listing. This hub only lines the three patterns up so a Wish-class answer is not copied onto Magic.</p>
<p>On the Wish-class notes, decks 7, 8 and 9 are the quiet core, with cabin decks above and below. Deck 2 shares the deck with the kids' clubs and sits under dining on deck 3. Concierge rooms are on decks 10 to 13, near the pools, which is convenient and busier. Start with <a href="{u("/ships/disney-wish/")}">Disney Wish</a> if that is the ship, and do not assume <a href="{u("/ships/disney-treasure/")}">Disney Treasure</a> has invented a new deck order. The Wish-class notes are shared because the listings match, and each page still has its own facts table.</p>
<p>Dream class is a different stack. Deck 2 mixes cabins with Enchanted Garden and sits under the lobby, shops and dining on deck 3. Deck 5 mixes cabins with the kids' and teen clubs. Decks 6 to 10 are cabin decks, with the bridge on deck 10, under the lido, pools and spa on deck 11. <a href="{u("/ships/disney-dream/")}">Disney Dream</a> is the page to open. Fantasy uses the same Dream-class notes.</p>
<p>Magic class is smaller again. Wikipedia figures already on the ship pages give Magic 83,338 gross tons and 1,750 guests at double occupancy, and Wonder 84,130 gross tons. Deck 5 mixes cabins with the kids' club and sits above the promenade and shops on deck 4. Deck 9 is the lido, pools and spa, so deck 8 is the cabin deck directly underneath, and deck 10 is the adults' area, sports and a waterslide. Read <a href="{u("/ships/disney-magic/")}">Disney Magic</a> before you treat a Wish-class "deck 8" tip as if it meant the same thing here. The <a href="{u("/guides/cruise-cabins-to-avoid/")}">cabins to avoid</a> guide is the general version of that overhead-noise point.</p>'''
        faqs = [
            ("Is deck 8 a quiet cabin deck on every Disney ship?",
             "No. On the Wish-class ships in this guide, decks 7 to 9 are the sandwiched cabin decks. On Magic and Wonder, deck 8 sits directly under the lido on deck 9. The deck number is not the advice. The neighbour above it is."),
            ("Which Disney ships share a layout?",
             "Wish, Treasure and Destiny share the Wish-class notes. Dream and Fantasy share the Dream-class notes. Magic and Wonder share the Magic-class notes. Open the ship, not the line, before you pick a deck."),
        ]
        return html, faqs
    if k == "celebrity":
        html = f'''<h2>Two Edge-class sizes, then a different Solstice stack</h2>
<p>The seven Celebrity ships here are not one deck plan with the name swapped. Edge and Apex are the smaller Edge-class hulls. Beyond and Ascent are the later, larger ones. Reflection, Equinox and Solstice are Solstice class, and their pool deck is not deck 14 in the Edge-class sense.</p>
<p>Wikipedia infoboxes checked 21 Nov 2026 list <a href="{u("/ships/celebrity-beyond/")}">Celebrity Beyond</a> and <a href="{u("/ships/celebrity-ascent/")}">Celebrity Ascent</a> at 141,420 gross tons and 3,260 guests at double occupancy. Beyond entered service on 21 April 2022. Ascent entered service on 22 November 2023. The figures already on the ship pages put <a href="{u("/ships/celebrity-edge/")}">Celebrity Edge</a> at 130,818 gross tons and 2,918 guests, in service December 2018, built at STX France, and <a href="{u("/ships/celebrity-apex/")}">Celebrity Apex</a> at the same 130,818 gross tons and 2,910 guests, in service March 2020, built at Chantiers de l'Atlantique. Apex's own infobox was not re-opened on 21 Nov. The size gap is the point: copying an Edge tip onto Beyond copies it onto a larger ship.</p>
<p>The shared Edge-class notes, from the deck labels read 16 Nov 2026, still apply to all four: the Infinite Veranda is not a chair-and-table balcony, partial-view codes are marked by Celebrity, deck 12 sits under the pools because there is no deck 13, and the Magic Carpet moves on the starboard side. Those notes do not say the four ships are the same size. For a party of five, Edge's own stateroom page, checked 21 Nov 2026, does not label a single room as sleeping 5. The number it does print is for the Iconic Suite connected to the Royal Suite, which it says sleeps 10. The <a href="{u("/guides/cabins-for-five/")}">family-of-five guide</a> has the line-by-line version of that.</p>
<h2>Solstice class does not borrow Edge deck numbers</h2>
<p>On the Solstice-class notes, decks 4 and 5 are the promenade, casino, entertainment and shops, and deck 6 is the first of the cabin decks that run through deck 11. The lawn, sports and the kids' and teen areas are deck 15, above the lido. That is a different stack from Edge, where deck 14 is the lido and deck 12 is the top cabin deck under it.</p>
<p>The three Solstice ships then split on the top of the cabin block. <a href="{u("/ships/celebrity-reflection/")}">Celebrity Reflection</a> puts the spa on deck 12 and suites with the lido, sundeck and pools on deck 14. <a href="{u("/ships/celebrity-equinox/")}">Celebrity Equinox</a> puts pools on the top cabin deck, deck 12, under the lido sundeck on deck 14. <a href="{u("/ships/celebrity-solstice/")}">Celebrity Solstice</a> puts the spa, solarium, pools and a sundeck on deck 12, under the lido on deck 14. A "deck 12" warning is not the same sentence on all three. The <a href="{u("/guides/quietest-cruise-cabins/")}">quietest-decks table</a> lists the sandwiched decks ship by ship.</p>'''
        faqs = [
            ("Are Celebrity Edge and Celebrity Beyond the same size?",
             "No. Wikipedia infoboxes checked 21 Nov 2026 list Beyond and Ascent at 141,420 gross tons and 3,260 guests at double occupancy. Edge's page lists 130,818 gross tons and 2,918 guests. Apex's page lists 130,818 gross tons and 2,910 guests."),
            ("Does deck 12 mean the same thing on every Celebrity ship here?",
             "No. On the Edge-class ships, deck 12 is the top cabin deck under the pools on deck 14, and there is no deck 13. On Solstice class, deck 6 starts the cabin run and deck 15 is the lawn. Equinox and Solstice also put pools on deck 12 itself. Reflection puts the spa there and the suites up on the lido."),
        ]
        return html, faqs
    if k == "holland-america":
        html = f'''<h2>Pinnacle class and Signature class are not the same quiet deck</h2>
<p>Holland America on this site is five ships and two classes. Rotterdam, Nieuw Statendam and Koningsdam are Pinnacle class. Eurodam and Nieuw Amsterdam are Signature class. The numbers below are the ones already on each ship page, from the Wikipedia infoboxes those pages were checked against on 16 Nov 2026. This hub was written 21 Nov 2026 to put the two classes side by side. It is not a new measurement of the ships, and it does not claim a cabin that sleeps five, because no Holland America occupancy page was opened that day. That question, for the lines that were checked, is the <a href="{u("/guides/cabins-for-five/")}">family-of-five guide</a>.</p>
<p>Pinnacle class, on the deck labels: deck 1 mixes cabins with the lobby. Decks 2 and 3 are lounges, shops, the casino and dining, with no cabins. Decks 4 to 8 are cabin decks, and the bridge is on deck 8. Deck 9 is the lido, pools, spa and sundeck, so deck 8 is the cabin deck directly under it. Deck 10 mixes cabins with the kids' and teen areas. Deck 11 mixes cabins with sports. Deck 12 is the Explorations Lounge, The Retreat and an adults' sundeck, with no cabins. The guest counts already on the pages are 2,668 on <a href="{u("/ships/rotterdam/")}">Rotterdam</a> (99,935 gross tons), 2,666 on <a href="{u("/ships/nieuw-statendam/")}">Nieuw Statendam</a> (99,902) and 2,650 at double occupancy on <a href="{u("/ships/koningsdam/")}">Koningsdam</a> (99,863). Close, and not identical.</p>
<p>Signature class keeps the low public block and changes the top. Deck 1 still mixes cabins with the lobby, and decks 2 and 3 are still the promenade, casino, lounge, shops and dining. Decks 4 to 8 are cabin decks, and deck 7 also lists a suite lounge, which the Pinnacle notes do not. Deck 9 is the lido, so deck 8 is again directly under it. Deck 10 mixes cabins with the kids' and teen areas. Deck 11 mixes cabins with the observation area, sports and the Crow's Nest, instead of stopping at a Retreat deck with no cabins. <a href="{u("/ships/eurodam/")}">Eurodam</a> is listed at 86,273 gross tons and 2,104 guests. <a href="{u("/ships/nieuw-amsterdam/")}">Nieuw Amsterdam</a> is listed at 86,700 gross tons and 2,106 guests.</p>
<p>Eurodam has a date the others do not. Its ship page already notes that Holland America posts a separate deck plan for sailings after 24 March 2027, and that this site follows the current listing. That sentence is Eurodam's. It is not copied onto Nieuw Amsterdam. The <a href="{u("/guides/cruise-cabins-to-avoid/")}">cabins to avoid</a> guide is the general version of the "deck under the lido" point, which on both of these classes is deck 8.</p>'''
        faqs = [
            ("Is deck 8 a quiet cabin on Holland America?",
             "Not on these five ships. On both Pinnacle class and Signature class, deck 9 is the lido, so deck 8 sits directly under the pools. The sandwiched cabin decks are lower in the run, from deck 4 upward, and deck 7 on Signature class also lists a suite lounge."),
            ("Does Eurodam keep this deck plan after March 2027?",
             "Holland America's Eurodam page links a separate deck plan for sailings after 24 March 2027. The map on our Eurodam page follows the current listing. Nieuw Amsterdam's page does not carry that date."),
        ]
        return html, faqs
    if k == "princess":
        html = f'''<h2>Sphere, Royal and Crown do not share a deck 8</h2>
<p>Princess on this site is three layouts, and the Royal-class ships are not even one layout. The figures below are the ones already on each ship page (Wikipedia infoboxes, those pages checked 16 Nov 2026). This hub was written 21 Nov 2026 to stop a Sphere answer being pasted onto Ruby. No Princess occupancy page was opened that day, so this hub does not name a cabin that sleeps five. The lines that were checked are in the <a href="{u("/guides/cabins-for-five/")}">family-of-five guide</a>.</p>
<p>Sphere class is <a href="{u("/ships/sun-princess/")}">Sun Princess</a> and <a href="{u("/ships/star-princess/")}">Star Princess</a>. Both pages list 177,882 gross tons and 4,300 guests. Sun entered service in February 2024. Star's page lists October 2025. The Sphere notes put Reserve Collection Cabana Mini-Suites on deck 9, the promenade deck, which also has the lobby and Lido Marketplace. Decks 11, 12 and 14 are the sandwiched cabin decks. Deck 10 is one floor above the promenade. Deck 15 sits under deck 16. Deck 17 mixes cabins with the Dome and the lido. Sun's notes add a single-occupancy inside category (IS) on deck 10. Star's notes do not. Do not give Star that solo room unless Princess's own plan shows it.</p>
<p>Royal class splits into three neighbour patterns, which is the detail a class label hides. <a href="{u("/ships/discovery-princess/")}">Discovery Princess</a> (145,000 gross tons, 3,660 guests, in service March 2022) mixes cabins with the lido on both deck 16 and deck 17. <a href="{u("/ships/enchanted-princess/")}">Enchanted Princess</a> and <a href="{u("/ships/sky-princess/")}">Sky Princess</a> (both 145,281 gross tons and 3,660 guests) put the lido cabins on deck 16 and the kids' and teen areas on deck 17. <a href="{u("/ships/royal-princess/")}">Royal Princess</a> (142,714 gross tons, 3,600 guests) and <a href="{u("/ships/majestic-princess/")}">Majestic Princess</a> (144,216 gross tons, 3,560 guests) put cabins with the lido on deck 16 and give deck 17 to the sundeck, the adults' area, kids and teens, with no cabins on 17. Deck 8 on all of these is the first cabin deck above the Promenade on deck 7. "Deck 17" is a cabin deck on Discovery, Enchanted and Sky, and it is not a cabin deck on Royal or Majestic.</p>
<p><a href="{u("/ships/ruby-princess/")}">Ruby Princess</a> is the Crown-class ship, listed at 113,561 gross tons and 3,080 guests, in service November 2008. Cabins start on deck 5, mixed with the plaza, dining and the lobby, under the casino and shops on deck 6. Deck 14 mixes cabins with the bridge and a pool. Deck 15 mixes cabins with the lido, under the sundeck and spa on deck 16. A Sun Princess deck number does not transfer. The <a href="{u("/guides/quietest-cruise-cabins/")}">quietest-decks table</a> is the ship-by-ship list.</p>'''
        faqs = [
            ("Do all Royal-class Princess ships put cabins on deck 17?",
             "No. Discovery, Enchanted and Sky mix cabins onto deck 17. Royal and Majestic give deck 17 to the sundeck, the adults' area, kids and teens, with no cabins. Deck 16 is the lido cabin deck on all five."),
            ("Is Sun Princess the same layout as Ruby Princess?",
             "No. Sun and Star are Sphere class, at 177,882 gross tons, with cabana mini-suites on the promenade deck. Ruby is Crown class, at 113,561 gross tons, with cabins starting on deck 5 beside the plaza. The deck numbers are not advice you can carry from one to the other."),
        ]
        return html, faqs
    return "", []
def line_pages():
    cards = []
    for k, L in LINES.items():
        ss = [s for s in SHIPS if s["line"] == k]
        classes = list(dict.fromkeys(s["facts"].get("cls") for s in ss if s["facts"].get("cls")))
        def card(s):
            cls = s["facts"].get("cls", "")
            head = f"{E(cls)}. " if cls else ""
            if LEGAL_HOLD_CRUISEMAPPER:
                return (
                    f'<li class="card"><h2><a href="{u(ship_path(s))}">{E(s["name"])}</a></h2>'
                    f'<p>{head}Official deck plan: <a href="{E(s["official"])}" rel="nofollow noopener" target="_blank">view on {E(L["short"])}</a>. Deck noise map held {E(HOLD_ASOF_H)}.</p></li>'
                )
            pool = f' Under the pool deck: {E(rng(s["_pool"]))}.' if s["_pool"] else ""
            return f'<li class="card"><h2><a href="{u(ship_path(s))}">{E(s["name"])}</a></h2><p>{head}Quiet cabin decks: {E(rng(s["_quiet"])) or "none fully enclosed"}.{pool}</p></li>'
        items = "".join(card(s) for s in ss)
        klass = f" ({', '.join(classes)})" if classes else ""
        p = f"/lines/{k}/"
        faqs = [
            (f'Which {L["short"]} cabin should I book?', f'Start with a deck that has cabins directly above and below, midship and away from elevators. The cards below list those quiet decks for each {L["short"]} ship we cover.'),
            (f'Which {L["short"]} ships are on this page?', f'{len(ss)} ships: {join_names(s["name"] for s in ss)}.'),
            (f'Do these {L["short"]} ships share cabin decks?', "Ships of the same class share a layout, so the same decks tend to be quiet or noisy on sister ships. Open a ship for its deck noise map."),
        ]
        h1 = f'{L["name"]}: which cabin to book'
        line_extra, line_faqs = _line_bundle(k)
        if line_faqs:
            faqs = line_faqs + faqs
        byline = compare = mid_reads = end_reads = ""
        if line_extra:
            byline = f'<p class="byline">By the Which Cabin editorial team. <a href="{u("/methodology/")}">How we check a ship</a>.</p>'
            line_extra = line_extra + "\n"
            compare = _line_compare(k) + "\n"
            mid_reads = next_reads(p, _line_reads(ss), "Keep reading")
            end_reads = next_reads(p, _line_reads(ss), "Next reads")
        hero = hero_figure("cruise-hump-cabin.jpg", "Daylit cruise balcony cabin with a wider opening onto the sea, no people and no logos")
        if LEGAL_HOLD_CRUISEMAPPER:
            answer = f'Cabin guides for {len(ss)} {E(L["short"])} ships{E(klass)}. Each ship page links the official deck plan. CruiseMapper-derived noise maps are held as of {E(HOLD_ASOF_H)}.'
            faqs = [
                (f'Which {L["short"]} cabin should I book?', f'Open the ship page and use the official {L["short"]} deck plan link. CruiseMapper-derived quiet-deck lists are held as of {HOLD_ASOF_H}.'),
                (f'Which {L["short"]} ships are on this page?', f'{len(ss)} ships: {join_names(s["name"] for s in ss)}.'),
                (f'Do these {L["short"]} ships share cabin decks?', "Ships of the same class often share a layout, but confirm on each ship's official plan."),
            ]
        else:
            answer = f'Cabin guides for {len(ss)} {E(L["short"])} ships{E(klass)}. Ships of the same class share a layout, so the same decks tend to be quiet or noisy across sister ships.'
        body = f'''<h1>{E(h1)}</h1>{byline}{hero}<p class="answer">{answer}</p>
{line_extra}{compare}<ul class="cards">{items}</ul>{mid_reads}<p class="note">Official fleet pages: {link((L["name"] + " ships", L["url"]))}. Which Cabin is independent and not affiliated with {E(L["name"])}.</p>
{faq_block(faqs)}{end_reads}{related(p) if not line_extra else ""}'''
        if LEGAL_HOLD_CRUISEMAPPER:
            desc = f'Which {L["short"]} cabin should I book? Official deck plan links and timestamped facts on {len(ss)} ships, including {ss[0]["name"]}.'
            line_modified = HOLD_ASOF
        else:
            desc = f'Which {L["short"]} cabin should I book? Quiet decks, seasickness picks and cabins to avoid on {len(ss)} ships, including {ss[0]["name"]}.'
            line_modified = ADDED5 if k in ("celebrity", "holland-america", "princess") else (ADDED4 if line_extra else (ADDED2 if k == "royal-caribbean" else ADDED))
        published = ADDED if line_extra else None
        write(p, page(p, f'Which {L["short"]} Cabin Should I Book', desc, body, [article_ld(h1, p, line_modified, published), faq_ld(faqs)], [("/", "Home"), ("/lines/", "Cruise lines"), (p, L["short"])], modified=line_modified, og_type="article"))
        cards.append(f'<li class="card"><h2><a href="{u(p)}">{E(L["name"])}</a></h2><p>{", ".join(E(s["name"]) for s in ss)}</p></li>')
    if LEGAL_HOLD_CRUISEMAPPER:
        faqs = [
            ("Which cruise line cabin should I book?", "Pick the line, then the ship. Each ship page links the cruise line's official deck plan. Quiet-deck tables from CruiseMapper are held."),
            ("Which cruise lines are covered?", join_names(L["name"] for L in LINES.values()) + "."),
        ]
        h1 = "Cabin guides by cruise line"
        body = f'<h1>{h1}</h1><p class="answer">Choose a cruise line to see every ship we cover, with official deck plan links. Deck noise maps held {E(HOLD_ASOF_H)}.</p><ul class="cards">{"".join(cards)}</ul>{faq_block(faqs)}{related("/lines/")}'
        write("/lines/", page("/lines/", "Which Cruise Line Cabin to Book", f"Which cruise line cabin should I book? Official deck plan links across {len(LINES)} lines.", body, [article_ld(h1, "/lines/", HOLD_ASOF), faq_ld(faqs)], [("/", "Home"), ("/lines/", "Cruise lines")], modified=HOLD_ASOF, og_type="article"))
        return
    faqs = [
        ("Which cruise line cabin should I book?", "Pick the line, then the ship. Each line page lists the quiet cabin decks and the deck under the pool for every ship we cover."),
        ("Which cruise lines are covered?", join_names(L["name"] for L in LINES.values()) + "."),
    ]
    h1 = "Cabin guides by cruise line"
    body = f'<h1>{h1}</h1><p class="answer">Choose a cruise line to see every ship we cover, with its quiet decks and the decks under the pool.</p><ul class="cards">{"".join(cards)}</ul>{faq_block(faqs)}{related("/lines/")}'
    write("/lines/", page("/lines/", "Which Cruise Line Cabin to Book", f"Which cruise line cabin should I book? Quiet decks and the deck under the pool on {len(LINES)} lines.", body, [article_ld(h1, "/lines/", ADDED2), faq_ld(faqs)], [("/", "Home"), ("/lines/", "Cruise lines")], modified=ADDED2, og_type="article"))

def article_thumb(src, alt, caption="AI-generated image"):
    return (f'<figure class="article-thumb"><a href="{u("/image-policy/")}">'
            f'<img src="{u(src)}" alt="{E(alt)}" width="1280" height="720" loading="eager" decoding="async"></a>'
            f'<figcaption>{E(caption)}. <a href="{u("/image-policy/")}">Image policy</a>.</figcaption></figure>')

def hero_figure(filename, alt):
    """News-photo thumbnail. Omitted until the file is in assets/. Caption links to the image policy."""
    path = os.path.join(ROOT, "assets", filename)
    if not os.path.isfile(path):
        return ""
    src = f"/assets/{filename}"
    return article_thumb(src, alt)

def guide(path, title, h1, desc, inner, faqs, srcs, modified=ADDED, thumb=None, mid=None, end_related=True, og_image=None):
    if path in globals().get("_GUIDE_SKIP", set()):
        return
    thumb_h = ""
    img=None
    if thumb:
        src, alt, *rest = thumb
        cap = rest[0] if rest else "AI-generated image"
        if os.path.isfile(os.path.join(ROOT, src.lstrip("/"))):
            thumb_h = article_thumb(src, alt, cap)
            img = src
    mid_h = mid or ""
    end_h = related(path) if end_related else ""
    body = f'<article class="prose"><h1>{E(h1)}</h1>{thumb_h}{inner}{mid_h}{faq_block(faqs)}<section class="sources"><h2>Sources</h2><ul>' + "".join(f"<li>{link(x)}</li>" for x in srcs) + f'</ul><p class="note">Retrieved {humandate(modified)}.</p></section>{end_h}</article>'
    write(path, page(path, title, desc, body, [article_ld(h1, path, modified, image=img), faq_ld(faqs)], [("/", "Home"), (path, h1)], modified=modified, og_type="article", og_image=og_image or img))

def guides():
    ex = ship_by("symphony-of-the-seas")
    global _GUIDE_SKIP
    _GUIDE_SKIP = set()
    if LEGAL_HOLD_CRUISEMAPPER:
        import hold_guides
        _GUIDE_SKIP = hold_guides.write_core(globals())
    if not LEGAL_HOLD_CRUISEMAPPER:
        guide("/guides/how-to-choose-a-cruise-cabin/", "Which Cruise Cabin Should I Book", "How to choose a cruise cabin",
          "How to choose a cruise cabin: pick the deck first, then the spot on the deck, then the room type. Quiet decks, seasickness, views and the cabins to avoid.", f'''
    <div class="answer"><p><strong>Short answer:</strong> choose the deck first, then the position on the deck, then the room type. A cabin on a deck with cabins above and below, midship and away from elevators, beats a fancier room under the pool deck.</p></div>
    <h2>1. Choose the deck</h2><p>Look at what is directly above and below the deck. The best cabin decks are sandwiched between other cabin decks. The worst for light sleepers sit directly under a pool, sports or buffet deck (deck chairs and set-up start early) or directly above a theatre, casino, nightclub or promenade (busy late). Our <a href="{u('/guides/quietest-cruise-cabins/')}">quietest decks table</a> lists the sandwiched decks for every ship we cover.</p>
    <h2>2. Choose the spot on the deck</h2><ul><li><strong>Midship</strong> moves least in a swell and is close to the main elevators.</li><li><strong>Forward</strong> cabins feel the most pitching; the CDC advises avoiding the bow if you are prone to motion sickness. The lowest forward cabins are also close to the bow thrusters and anchor gear.</li><li><strong>Aft</strong> cabins can have wide wake views from corner balconies, and are often quiet at night, but some ships have more vibration at the stern.</li><li>Avoid cabins beside elevator lobbies, stair landings, laundry rooms and service doors (unlabelled blocks on the deck plan) if you are a light sleeper.</li></ul>
    <h2>3. Choose the room type</h2><ul><li><strong>Interior:</strong> cheapest and darkest, good for sleep. Some ships sell virtual-window or promenade-view interiors.</li><li><strong>Oceanview:</strong> a window, which helps with seasickness because you can see the horizon.</li><li><strong>Balcony:</strong> private outdoor space. Read the category: inward-facing, promenade-view and partial-view balconies cost less but give a different view.</li><li><strong>Suites and ship-within-a-ship areas</strong> (The Haven, MSC Yacht Club, The Retreat, Disney Concierge) add space and private areas.</li></ul>
    <p>If five people need one cabin, the room type is an occupancy question before it is a view question. The <a href="{u('/guides/cabins-for-five/')}">family-of-five guide</a> lists only the categories each line\'s own page prints at 5 guests or more. A room with "family" in the name is not automatically one of them.</p>
    <h2>4. Check the category name for warnings</h2><p>Lines flag compromises in the category name or on the deck plan legend: "partial view", "obstructed view", "inward facing", "promenade view". Cabins one deck above the lifeboats are the usual obstructed-view rooms.</p>
    <h2>5. Guarantee cabins</h2><p>A guarantee fare means the line picks your cabin within a category. It is cheaper, but you cannot choose the deck, so it is a poor bet for light sleepers or anyone prone to seasickness.</p>
    <h2>Worked example: {E(ex["name"])}</h2><p>On <a href="{u(ship_path(ex))}">{E(ex["name"])}</a>, decks {E(rng(ex["_quiet"]))} are the sandwiched cabin decks, while deck {E(rng(ex["_pool"]))} sits directly under the pool and sports deck. So a midship balcony on deck {E(ex["_quiet"][len(ex["_quiet"]) // 2])} is a strong all-round pick.</p>
    <h2>Ship-by-ship guides</h2><p>See the <a href="{u('/ships/')}">full list of ship guides</a>.</p>''',
          [("What is the best location for a cruise cabin?", "Midship, on a deck with cabin decks directly above and below, and away from elevators and service doors. That combination gives the least motion and the least noise."),
           ("Is it better to be on a high or low deck on a cruise ship?", "Lower decks move less in rough seas, which helps with seasickness. Higher decks are closer to the pools and buffet and often have more balcony cabins. The deck directly under the pool deck is the one to avoid if you sleep lightly."),
           ("Are aft cabins good on a cruise?", "Aft cabins can have large wake-view balconies and are often quieter at night. Some ships have more vibration and motion at the stern than midship, so if you are prone to seasickness choose midship instead."),
           ("Should I book a guarantee cabin?", "Only if price matters more than location. With a guarantee fare the line assigns the cabin, so you cannot avoid noisy or forward decks.")],
          [CDC] + [(f'{LINES[s["line"]]["name"]}: {s["name"]} deck plans', s["official"]) for s in SHIPS[:3]])

        guide("/guides/best-cabin-for-seasickness/", "Which Cabin Is Best for Seasickness", "Best cruise cabin location for seasickness",
          "The best cruise cabin for seasickness is low and midship with a view of the horizon. Why, what the CDC says, and the exact decks on each ship.", f'''
    <div class="answer"><p><strong>Short answer:</strong> book a cabin midship on one of the lowest passenger decks, with a window or balcony if you can. That is where the ship moves least, and a view of the horizon reduces symptoms.</p></div>
    <h2>Why low and midship</h2><p>A ship pitches around its middle, so the ends move most and the middle least. The CDC's guidance on motion sickness lists avoiding the locations of maximum motion, such as the bow of a ship, and getting a visual horizon reference among the behavioural countermeasures. Higher decks also sway more in a roll than lower ones.</p>
    <h2>Window or no window?</h2><p>The CDC lists obtaining a visual horizon reference as one of the measures shown to give some protection on ships. An oceanview or balcony cabin lets you see the horizon; an interior cabin does not, though you can head to a low, midship public deck with windows instead.</p>
    <h2>Lowest cabin decks, ship by ship</h2><div class="tablewrap"><table class="list"><thead><tr><th scope="col">Ship</th><th scope="col">Lowest cabin decks</th></tr></thead><tbody>{"".join(f'<tr><td><a href="{u(ship_path(s))}">{E(s["name"])}</a></td><td>{E(rng(s["_cab"][:2]))}</td></tr>' for s in SHIPS)}</tbody></table></div>
    <p class="note">Low decks can share space with dining rooms, kids' clubs or the medical centre, and the lowest forward cabins are near the bow thrusters, so check each ship's page for the trade-offs.</p>
    <h2>Other things that help</h2><p>Medication and behavioural tips are covered in the CDC's guidance. This page is general information, not medical advice: talk to a doctor or pharmacist about medication before you sail.</p>''',
          [("Where should I book a cabin if I get seasick?", "Midship on the lowest passenger decks, ideally with a window or balcony so you can see the horizon."),
           ("Is an aft cabin bad for seasickness?", "Aft is better than forward but usually worse than midship, because the ends of the ship move more when it pitches."),
           ("Do balcony cabins help with seasickness?", "They can. The CDC lists a visual horizon reference among the countermeasures shown to give some protection on ships, and a balcony or window gives you one.")],
          [CDC], modified=ADDED2)

        guide("/guides/cruise-cabins-to-avoid/", "Which Cruise Cabins Should I Avoid", "Cruise ship cabins to avoid",
          "Which cruise cabins to avoid: under the pool deck, over the theatre or nightclub, forward low decks, next to elevators, connecting doors and partial views.", f'''
    <div class="answer"><p><strong>Short answer:</strong> avoid cabins directly under a pool, sports or buffet deck, directly over a theatre, casino or promenade, low and forward near the thrusters, beside elevators or service doors, and any category labelled partial or obstructed view.</p></div>
    <ol class="steps"><li><strong>Under the pool or Lido deck.</strong> Deck chairs, cleaning and set-up start early. Every ship page lists the deck that sits directly under the pools.</li>
    <li><strong>Over the theatre, casino, nightclub or promenade.</strong> These stay busy late. Bass carries upward through the structure.</li>
    <li><strong>Under the running track or sports court.</strong> Footsteps and ball games overhead.</li>
    <li><strong>Low and forward.</strong> Closest to the bow thrusters and anchor gear, which can be loud when docking, and forward cabins feel the most motion.</li>
    <li><strong>Next to elevators, stair landings and crew doors.</strong> Foot traffic and doors banging. Unlabelled blocks on a deck plan are usually service areas.</li>
    <li><strong>Connecting cabins</strong> if you are not travelling with the people next door: the connecting door lets more sound through than a wall.</li>
    <li><strong>Partial or obstructed view.</strong> Usually lifeboats or structure in the way. Lines label these, so read the category name.</li>
    <li><strong>Inward-facing or promenade-view balconies</strong> if you want a sea view. They overlook an inside neighbourhood or promenade instead.</li></ol>
    <h2>Decks directly under the pool, ship by ship</h2><div class="tablewrap"><table class="list"><thead><tr><th scope="col">Ship</th><th scope="col">Cabin deck under pool, sports or buffet areas</th></tr></thead><tbody>{"".join(f'<tr><td><a href="{u(ship_path(s))}">{E(s["name"])}</a></td><td>{E(rng(s["_pool"])) or "None directly under"}</td></tr>' for s in SHIPS)}</tbody></table></div>''',
          [("Which cabin is the worst on a cruise ship?", "For most people, a cabin directly under the pool deck or directly above a nightclub or theatre, because of noise. For people prone to seasickness, a low forward cabin."),
           ("Are cabins near the elevator bad?", "They are convenient but get more foot traffic and noise. A few doors away from the elevator lobby gives you most of the convenience with less noise."),
           ("What does obstructed view mean on a cruise?", "Something, usually a lifeboat or part of the ship's structure, blocks some of the window or balcony view. Lines price and label these cabins separately.")],
          [CDC] + [(f'{LINES[s["line"]]["name"]}: {s["name"]} deck plans', s["official"]) for s in SHIPS[6:9]], modified=ADDED2)

        rows = "".join(f'<tr><td><a href="{u(ship_path(s))}">{E(s["name"])}</a></td><td>{E(LINES[s["line"]]["short"])}</td><td>{E(rng(s["_quiet"])) or "None"}</td><td>{E(rng(s["_pool"])) or "None"}</td></tr>' for s in SHIPS)
        guide("/guides/quietest-cruise-cabins/", "Which Cruise Cabin Decks Are Quietest", "The quietest cabin decks on every big cruise ship",
          f"The quietest cabin decks on {len(SHIPS)} big cruise ships: decks with cabins directly above and below, plus the deck under the pools to avoid.", f'''
    <div class="answer"><p><strong>Short answer:</strong> the quietest cabins are on decks that have other cabin decks directly above and below. This table lists those decks for every ship we cover, plus the cabin deck that sits directly under the pool, sports or buffet areas.</p></div>
    <div class="tablewrap"><table class="list"><thead><tr><th scope="col">Ship</th><th scope="col">Line</th><th scope="col">Quiet cabin decks</th><th scope="col">Cabin deck under pools/sports</th></tr></thead><tbody>{rows}</tbody></table></div>
    <h2>How we worked it out</h2><p>For each ship we took the deck-by-deck listing of the current deck plan and marked each deck as cabins, public venues or a mix. A cabin deck counts as quiet when the decks directly above and below are also cabin decks. It is a deck-level shortcut: a venue may only fill part of a deck, so a cabin at the far end can still be quiet. Details on our <a href="{u('/methodology/')}">sources and methods</a> page.</p>
    <p>You may cite or link this table with a credit to Which Cabin.</p>''',
          [("What is the quietest cabin on a cruise ship?", "A midship cabin on a deck with cabin decks directly above and below, a few doors from the elevators and not next to a connecting door or service area."),
           ("Are higher decks quieter on a cruise ship?", "Not automatically. The top cabin deck is often directly under the pool or sports deck. The quietest decks are usually in the middle of the ship's cabin block.")],
          [(f'CruiseMapper: {s["name"]} deck plans', DECKS[s["cm"]]["index"]) for s in SHIPS[:4]] + [(f'{LINES[s["line"]]["name"]}: {s["name"]} deck plans', s["official"]) for s in SHIPS[:4]], modified=ADDED2)

    connect_mid = next_reads("/guides/connecting-cruise-cabins/", [
        ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid", "Connecting doors are one of the noise trade-offs if you are not travelling as a group."),
        ("/guides/how-to-choose-a-cruise-cabin/", "How to choose a cabin", "Deck and position still matter more than the connecting door alone."),
        ("/guides/quietest-cruise-cabins/", "Quietest cabin decks", "Sandwiched decks for every ship we cover."),
        ("/guides/best-cabin-for-seasickness/", "Best cabin for seasickness", "Low and midship still wins if motion bothers you."),
    ], "Keep reading")
    connect_end = next_reads("/guides/connecting-cruise-cabins/", [
        ("/ships/", "Ship cabin guides", "Open your ship for its deck noise map and sister ships."),
        ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid", "Under the pool, over nightlife, elevators and partial views."),
        ("/guides/how-to-choose-a-cruise-cabin/", "How to choose a cabin", "Deck first, then spot on the deck, then room type."),
        ("/lines/", "Cruise line hubs", "Quiet decks by line before you open a ship page."),
    ], "Next reads")
    guide("/guides/connecting-cruise-cabins/",
      "Who Should Book Connecting Cruise Cabins",
      "Connecting cruise cabins: who they suit, and the noise trade-off",
      "Connecting cruise cabins suit families and groups who want a door between rooms. Light sleepers next to strangers should skip them.",
      f'''
<div class="answer"><p><strong>Short answer:</strong> book connecting cabins when your party fills both rooms and wants a private door between them. Skip a connecting cabin if the next room belongs to strangers: the door lets more sound through than a solid wall. Look for the connecting symbol on the line's deck plan, not only adjacent cabin numbers.</p></div>
<p>Connecting cabins (also called interconnecting or connecting staterooms) are two neighbouring rooms with an internal door. Each room keeps its own hallway door, bathroom and beds. When both bookings are yours, the steward can unlock the connecting door so the rooms work as one suite with an extra bathroom.</p>
<h2>Who connecting cabins are for</h2>
<ul>
<li><strong>Families who need two bathrooms and a door they control.</strong> Royal Caribbean's rooms page lists connecting rooms among the ways larger families stay close without one huge suite. Carnival's stateroom overview describes connecting rooms as cabins with a common door between them. Norwegian's stateroom page has a dedicated Connecting Staterooms section for groups who want to stay close.</li>
<li><strong>Friends or multi-generational groups</strong> who want privacy at night but easy access by day.</li>
<li><strong>Anyone who needs a minor in a second room.</strong> Lines still require an adult on the booking for each stateroom; connecting doors do not change that rule. Check the line's current minor policy before you lock the booking.</li>
</ul>
<p>Celebrity's Edge-series stateroom page states there are 178 possible connecting stateroom options on those ships, including combinations that join two Edge staterooms with Infinite Verandas, and suite pairs that sleep larger parties. Princess publishes interconnecting two-bedroom family suites on select ships (Ruby, Emerald, Crown and Caribbean Princess) that sleep up to eight and must be reserved through customer service rather than online; Star Princess fact sheet language also lists 100 connecting staterooms on that ship.</p>
<h2>The noise trade-off</h2>
<p>A connecting door is thinner than a cabin wall. If you book one connecting cabin and strangers book the other, you hear more of their TV, conversations and hallway-side door use than you would through a solid bulkhead. Our <a href="{u('/guides/cruise-cabins-to-avoid/')}">cabins to avoid</a> guide flags connecting cabins for light sleepers who are not travelling with the people next door. If quiet sleep is the priority, pick a non-connecting cabin on a <a href="{u('/guides/quietest-cruise-cabins/')}">sandwiched cabin deck</a> instead.</p>
<p>When both rooms are yours, the trade-off flips: the door is useful, and you control both sides. Keep the connecting door closed (and locked) when someone is napping, and ask the steward to unlock it after embarkation if it arrives locked.</p>
<h2>How to spot them on a deck plan</h2>
<ol class="steps">
<li>Open the line's official deck plan for your ship (linked from each of our <a href="{u('/ships/')}">ship pages</a>).</li>
<li>Find the legend symbol for connecting or interconnecting staterooms (often a double arrow or a marked shared wall).</li>
<li>Confirm both cabin numbers show that symbol between them. Cabins that only sit next to each other are adjoining, not connecting.</li>
<li>Check each room's occupancy on the plan or booking screen. Connecting does not merge occupancy limits: each cabin still has its own maximum.</li>
</ol>
<aside class="compare" aria-label="Check another guide"><h2>Check another guide</h2>
<p>Connecting rooms are one location choice. Deck noise and motion still matter.</p>
<p class="compare-links"><a href="{u('/guides/how-to-choose-a-cruise-cabin/')}">How to choose a cabin</a> · <a href="{u('/guides/cruise-cabins-to-avoid/')}">Cabins to avoid</a> · <a href="{u('/guides/quietest-cruise-cabins/')}">Quietest decks</a> · <a href="{u('/ships/')}">All ships</a></p></aside>
<h2>What connecting cabins are not</h2>
<ul>
<li><strong>Not a guarantee of a quiet deck.</strong> A connecting pair under the pool or over a theatre has the same overhead or underfoot noise as any other cabin there. Use the ship page's deck noise map first.</li>
<li><strong>Not the same as a suite.</strong> Two connecting insides or balconies give two bathrooms and more floor space, but they do not automatically include suite lounges or other suite perks unless the line's category says so (Celebrity documents some Edge suite-plus-non-suite connecting pairs that share Retreat access; that is a line-specific rule, not a fleetwide promise).</li>
<li><strong>Not advice to book or spend.</strong> We do not publish prices or sailings. This page only explains who the layout suits and what the deck plan symbols mean.</li>
</ul>
''',
      [("Who should book connecting cruise cabins?", "Families and groups who will occupy both rooms and want a private door between them. Light sleepers next to another party should choose a non-connecting cabin."),
       ("Are connecting cabins noisier?", "The connecting door passes more sound than a solid wall. That helps when both rooms are yours and hurts when strangers are on the other side."),
       ("How do I find connecting cabins on a deck plan?", "Use the line's deck plan legend for the connecting symbol between two cabin numbers. Adjacent cabins without that symbol do not open into each other."),
       ("Do connecting cabins change occupancy rules?", "No. Each stateroom keeps its own maximum occupancy, and minors still need an adult on the booking per the line's rules.")],
      [
        ("Royal Caribbean: cruise rooms and suites (connecting rooms)", "https://www.royalcaribbean.com/cruise-rooms"),
        ("Carnival: staterooms (connecting rooms)", "https://www.carnival.com/staterooms"),
        ("Norwegian Cruise Line: staterooms (Connecting Staterooms)", "https://www.ncl.com/staterooms"),
        ("Celebrity Cruises: staterooms (connecting options on Edge series)", "https://www.celebritycruises.com/things-to-do-onboard/staterooms"),
        ("Princess Cruises: staterooms (interconnecting family suites)", "https://www.princess.com/staterooms"),
        ("Princess Cruises: Star Princess fact sheet (100 connecting staterooms)", "https://www.princess.com/en-uk/news/backgrounders-and-fact-sheets/star-princess-fact-sheet"),
      ],
      modified=ADDED5,
      thumb=("/assets/connecting-cruise-cabins.jpg", "Empty cruise balcony cabin with a connecting door between two rooms", "AI-generated image")
        if os.path.isfile(os.path.join(ROOT, "assets/connecting-cruise-cabins.jpg")) else None,
      mid=connect_mid + connect_end,
      end_related=False)


    hump_reads = [
        ("/guides/guarantee-cabins/", "What a guarantee cabin gives up", "A different gamble: the line picks the deck, not you."),
        ("/ships/carnival-liberty/", "Carnival Liberty cabins", "The official plan we opened on 20 Nov 2026, which does not label a hump."),
        ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid", "Obstructed views, pool decks and connecting doors."),
        ("/guides/how-to-choose-a-cruise-cabin/", "How to choose a cabin", "Deck first, then the spot on the deck, then the room."),
    ]
    guide("/guides/hump-cabins/", "What Is a Hump Cabin on a Cruise?", "What is a hump cabin on a cruise ship?",
      "A hump cabin sits where the hull steps out. Plans opened 20 Nov 2026 do not use the word. Extra space is often the balcony.",
      f'''{hero_figure("cruise-hump-cabin.jpg", "Daylit cruise balcony cabin with a wider opening onto the sea, no people and no logos")}
<p class="byline">By the Which Cabin editorial team. <a href="{u('/methodology/')}">How we check a page</a>.</p>
<div class="answer"><p><strong>Short answer:</strong> a hump cabin is the passenger name for a stateroom on the part of the hull that steps outward, usually around midship. <a href="https://www.cruisecritic.com/articles/best-cabins-on-any-cruise-ship" rel="nofollow noopener">Cruise Critic's cabin guide</a>, checked 20 Nov 2026, calls that curve the hump and says cabins where the hull goes from narrower to wider can have angled balconies that are a bit roomier than a typical balcony. It does not say the inside of the room is larger. We do not name a ship as having one unless that ship's own deck plan shows the step.</p></div>
<h2>Why some of them are bigger</h2>
<p>The extra width of the hull has to land somewhere. On the ships that article is describing, it lands in the balcony: an angled one, where the side of the ship changes width, can be deeper than the balcony on the straight run of the same category. That is a geometry claim, not a promise of a second sofa. If a plan does not print a size, we do not invent one.</p>
<p>Passenger boards discuss the same shape on Celebrity's Solstice-class ships, and they argue about which balcony on the slant is the deep one. Those posts are not a deck plan. This page does not list <a href="{u('/ships/celebrity-equinox/')}">Celebrity Equinox</a> or <a href="{u('/ships/celebrity-solstice/')}">Celebrity Solstice</a> as hump ships.</p>
<h2>Plans opened on 20 Nov 2026</h2>
<p>Carnival's <a href="https://www.carnival.com/cruise-ships/carnival-liberty" rel="nofollow noopener">Liberty page</a> has a Download PDF link. The PDF saved that day (two pages, titled Deck Plans, Carnival Liberty) names the decks from Riviera (deck 1) through Sky (deck 14), lists oceanview categories 6A, 6B and 6C, and marks staterooms 2446 and 2449 as obstructed views in category 6B. It prints gross tonnage 110,000 and a double-occupancy capacity of 2,974. It does not use the word hump, and it does not give a square footage for those oceanviews. The side-on drawing shows the usual lifeboat bulge in the profile. A lifeboat bulge is not a hump cabin. Our <a href="{u('/ships/carnival-liberty/')}">Liberty cabin guide</a> uses that plan for noise, not for a hump call.</p>
<p>Celebrity's <a href="https://www.celebritycruises.com/cruise-ships/celebrity-equinox/deck-plans" rel="nofollow noopener">Equinox deck-plan page</a>, saved the same day, does not contain the word hump. We did not find a downloadable plan on that page that labels one.</p>
<aside class="compare" aria-label="Check another guide"><h2>Check another guide</h2>
<p>A hump is a shape in the hull. A guarantee fare is the line choosing the cabin for you. They get confused because both sound like a shortcut.</p>
<p class="compare-links"><a href="{u('/guides/guarantee-cabins/')}">Guarantee cabins</a> · <a href="{u('/guides/cruise-cabins-to-avoid/')}">Cabins to avoid</a> · <a href="{u('/ships/carnival-liberty/')}">Carnival Liberty</a></p></aside>
{next_reads("/guides/hump-cabins/", hump_reads, "Keep reading")}
<h2>How to spot one on a plan you have open</h2>
<p>Look at the outline of the deck, not the marketing name. A hump is a step or a curve in the side of the ship with cabins along it. Then read the category. If the plan says obstructed, it is an obstructed cabin, which <a href="{u('/guides/cruise-cabins-to-avoid/')}">cabins to avoid</a> already covers, whether or not the hull steps out beside it. If the plan gives two sizes for the same category, the larger one is the fact. If it gives one size, or none, the room is not "bigger" in any way we can cite.</p>
<p>Ships we have not opened a plan for are not on this page. Adding a name because a forum uses it would be a guess. The <a href="{u('/guides/how-to-choose-a-cruise-cabin/')}">how to choose</a> guide is the decision order when the plan does not show a hump at all: deck, then the spot on the deck, then the room type.</p>''',
      [("Are hump cabins bigger?", "Cruise Critic's guide, checked 20 Nov 2026, says angled balconies where the hull changes width may be roomier than a typical balcony. It does not say the interior is larger. The Carnival Liberty deck plan PDF opened the same day prints no square footage for its oceanviews."),
       ("Does Carnival Liberty have hump cabins?", "Its official deck plan PDF, downloaded 20 Nov 2026, does not use the word. It does label oceanview staterooms 2446 and 2449 as obstructed views. Those are obstructed cabins, not a cited hump."),
       ("Which ships have hump cabins?", "None of the official plans opened for this page on 20 Nov 2026 label one. Celebrity Equinox is discussed on passenger boards. Its deck-plan page that day did not contain the word, so it is not listed here.")],
      [("Cruise Critic: Best cabins on any cruise ship", "https://www.cruisecritic.com/articles/best-cabins-on-any-cruise-ship"),
       ("Carnival Cruise Line: Carnival Liberty", "https://www.carnival.com/cruise-ships/carnival-liberty"),
       ("Carnival Cruise Line: Carnival Liberty deck plan PDF", "https://www.carnival.com/-/media/f5ce40c3eac947bbbda1aed62cc38380.ashx"),
       ("Celebrity Cruises: Celebrity Equinox deck plans", "https://www.celebritycruises.com/cruise-ships/celebrity-equinox/deck-plans")],
      modified=ADDED5, end_related=True)

    gty_reads = [
        ("/guides/hump-cabins/", "What a hump cabin is", "A hull shape, not a fare. Most plans do not label it."),
        ("/guides/how-to-choose-a-cruise-cabin/", "How to choose a cabin", "What you give up when you cannot pick the deck."),
        ("/ships/icon-of-the-seas/", "Icon of the Seas cabins", "Oasis and Icon ships can assign a neighbourhood-view balcony."),
        ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid", "The decks a guarantee fare can still hand you."),
    ]
    guide("/guides/guarantee-cabins/", "What Is a Cruise Guarantee Cabin?", "What is a cruise guarantee cabin?",
      "A guarantee cabin books a category, not a deck. When Royal Caribbean, Carnival, NCL, Celebrity and Princess assign the room.",
      f'''{hero_figure("cruise-cabin-keycard-door.jpg", "A cruise cabin door and keycard lock in ordinary corridor light, no people and no logos")}
<p class="byline">By the Which Cabin editorial team. <a href="{u('/methodology/')}">How we check a page</a>.</p>
<div class="answer"><p><strong>Short answer:</strong> you book a category, such as inside, ocean view, balcony or suite. The line picks the cabin number and the deck later. You keep the category you booked. You give up choosing a quiet deck, a midship spot, or a clear view. Assignment timing is not the same on every line. The dates below are 20 Nov 2026.</p></div>
<h2>What you get, and what you give up</h2>
<p>You get a stateroom in the category the line agreed, or, where the line's own text says so, a higher one. You do not get to refuse the deck afterwards. <a href="{u('/guides/how-to-choose-a-cruise-cabin/')}">Choosing a cabin</a> starts with the deck because a balcony under the pool is still under the pool. A guarantee fare skips that step. It is a poor match for a light sleeper or for anyone who needs a particular bed or to be next to another cabin. It is a reasonable match only if the deck truly does not matter to you. That is a description of the trade, not a nudge to book one.</p>
<h2>What each line's own page says</h2>
<div class="tablewrap"><table class="list"><thead><tr><th scope="col">Line</th><th scope="col">What is fixed</th><th scope="col">When they assign the room</th></tr></thead><tbody>
<tr><td>Royal Caribbean</td><td>Interior, ocean view, balcony or suite. The number and location are theirs to choose. Views may be obstructed. On Oasis and Icon class ships the balcony may face Central Park, the Boardwalk or Surfside.</td><td>At their discretion, any time up until check-in at the port. Back-to-back cruises can be different cabins, so you may have to move on the changeover day.</td></tr>
<tr><td>Carnival</td><td>You choose the type (interior, balcony and the others on their page). Carnival chooses the location and the deck.</td><td>They say they will contact you with the location prior to sailing. Their page does not give a day count.</td></tr>
<tr><td>Norwegian</td><td>Sail Away categories IX, OX, BX and MX only. The assignment is at Norwegian's discretion.</td><td>Any time up to the day of sailing. The terms we checked do not promise a clear view.</td></tr>
<tr><td>Celebrity</td><td>A minimum category, not a specific stateroom. After it is allocated, Celebrity's conditions say they cannot take a change request. The room may have upper berths.</td><td>Any time until check-in at the port. A higher category is something they may offer. It is not something the conditions let you require.</td></tr>
<tr><td>Princess</td><td>The grade you booked, or higher. It can be anywhere on the ship. A queen bed is not assured, because not every room converts.</td><td>Often not until close to travel, and occasionally not until you embark. Princess asks you to check Manage Booking about a week before, by which time most cabins have been allocated.</td></tr>
</tbody></table></div>
<p class="note">Row by row, this is the line's wording, paraphrased, from the pages in Sources. It is not a Which Cabin rule layered on top.</p>
<aside class="compare" aria-label="Check another guide"><h2>Check another guide</h2>
<p>If you care where the room sits, pick the ship and the deck on that ship's page. A guarantee fare and a hump cabin solve different problems.</p>
<p class="compare-links"><a href="{u('/guides/hump-cabins/')}">Hump cabins</a> · <a href="{u('/ships/icon-of-the-seas/')}">Icon of the Seas</a> · <a href="{u('/guides/quietest-cruise-cabins/')}">Quietest decks</a></p></aside>
{next_reads("/guides/guarantee-cabins/", gty_reads, "Keep reading")}
<h2>Royal Caribbean, in their words</h2>
<p>The <a href="https://www.royalcaribbean.com/faq/questions/what-is-a-guarantee-stateroom" rel="nofollow noopener">guarantee FAQ</a> calls it a Guarantee or "We Pick" booking. The promotional categories on that page are WS for suite or deluxe, XB for balcony, XN for a neighbourhood-view balcony on Oasis and Icon class only, YO for ocean view and ZI for interior. Separate parties may not be berthed together. On <a href="{u('/ships/icon-of-the-seas/')}">Icon of the Seas</a> and the Oasis-class ships, a neighbourhood view is a real outcome, not a rumour. Our Icon page already flags inward-facing balconies for that reason.</p>
<h2>Carnival and Norwegian</h2>
<p>Carnival's <a href="https://www.carnival.com/cruise-deals/cruise-discounts/guarantee" rel="nofollow noopener">guarantee page</a> is short. You choose the type. They choose the stateroom location and the deck, and they contact you before sailing. Norwegian's <a href="https://www.ncl.com/cruise-deals/promotion-terms/sailaway" rel="nofollow noopener">Sail Away terms</a> limit the offer to categories IX, OX, BX and MX, and they say assignment can happen at any time up to the day of sailing.</p>
<h2>Celebrity and Princess</h2>
<p>Celebrity's English <a href="https://www.celebritycruises.com/guest-terms/master-booking-conditions-english/" rel="nofollow noopener">booking conditions for other locations</a>, section 1.8, are the page we used. The <a href="https://www.celebritycruises.com/guest-terms/united-kingdom-english/" rel="nofollow noopener">UK conditions</a> describe the same core rule, so this is not a single-market footnote. Both say the location is allocated any time until port check-in, changes are not accepted after that, and a higher category may be given at Celebrity's discretion. Upper berths, reached by a ladder, are allowed, and the conditions say those berths are for guests over 6, so they suggest not booking a guarantee if you are travelling with young children or need to be near someone else. Princess's <a href="https://www.princess.com/faq/pre-cruise" rel="nofollow noopener">pre-cruise FAQ</a> is the outlier on the clock: the number often arrives very late, sometimes at embarkation, and a queen bed is specifically not assured.</p>''',
      [("When is a guarantee cabin assigned?", "Royal Caribbean says any time until port check-in. Carnival says they will contact you prior to sailing and gives no day count. Norwegian's Sail Away terms say any time up to the day of sailing. Celebrity says any time until port check-in. Princess says often close to travel, occasionally at embarkation, and asks you to look about a week out."),
       ("Can the line give you a better category?", "Celebrity's conditions say they may move you to a higher category and that you cannot require it. Princess says the grade you booked, or higher. Royal Caribbean's FAQ promises the category type you booked and warns the view may be obstructed. None of these pages promise a particular deck."),
       ("What do you give up?", "The deck, the cabin number and, on several of these pages, an unobstructed view or a particular bed. You also may not be placed next to another party. If those matter, the line's own text says this is the wrong fare.")],
      [("Royal Caribbean: What is a guarantee or We Pick stateroom?", "https://www.royalcaribbean.com/faq/questions/what-is-a-guarantee-stateroom"),
       ("Carnival Cruise Line: We choose your room", "https://www.carnival.com/cruise-deals/cruise-discounts/guarantee"),
       ("Norwegian Cruise Line: Sail Away rates terms", "https://www.ncl.com/cruise-deals/promotion-terms/sailaway"),
       ("Celebrity Cruises: booking conditions, all other locations (section 1.8)", "https://www.celebritycruises.com/guest-terms/master-booking-conditions-english/"),
       ("Celebrity Cruises: United Kingdom booking conditions", "https://www.celebritycruises.com/guest-terms/united-kingdom-english/"),
       ("Princess Cruises: pre-cruise FAQ, cabin number allocation", "https://www.princess.com/faq/pre-cruise")],
      modified=ADDED5, end_related=True)

    from cabins_for_five import parts as five_parts
    five_path = "/guides/cabins-for-five/"
    five_mid = next_reads(five_path, [
        ("/ships/independence-of-the-seas/", "Independence of the Seas", "Ultra Spacious Ocean View and Spacious Interior are the rooms the deck plan marks at 6."),
        ("/ships/norwegian-joy/", "Norwegian Joy", "Family Oceanview and the Haven villa HH are up to 5. Family Inside stops at 4."),
        ("/ships/disney-wish/", "Disney Wish", "Accessible category 3A sleeps 5 here, and 4 on Disney Destiny."),
        ("/guides/cruise-cabins-to-avoid/", "Cabins to avoid", "A room that sleeps five can still sit under the pool."),
    ], "Keep reading")
    five_end = next_reads(five_path, [
        ("/guides/how-to-choose-a-cruise-cabin/", "How to choose a cabin", "Deck first, then the spot on the deck, then the room type."),
        ("/guides/quietest-cruise-cabins/", "Quietest cabin decks", "The sandwiched decks, ship by ship, after the occupancy is settled."),
        ("/ships/celebrity-beyond/", "Celebrity Beyond", "The line that did not print a single room sleeping 5."),
        ("/lines/carnival/", "Carnival ships", "Sleeps up to 5 is on the room-type page. Family Harbor's blurb has no number."),
    ], "Next reads")
    five_compare = ('<aside class="compare" aria-label="Check another line"><h2>Check another line</h2>'
                    '<p>Occupancy is published by the line, not by the ship class. Open the hub, then the ship.</p>'
                    '<p class="compare-links">' + " · ".join(
                        f'<a href="{u("/lines/" + k + "/")}">{E(L["short"])}</a>'
                        for k, L in LINES.items() if k in ("royal-caribbean", "carnival", "norwegian", "msc", "disney", "celebrity")
                    ) + f' · <a href="{u("/ships/")}">Every ship</a></p></aside>')
    five_inner, five_faqs, five_srcs = five_parts(u, five_mid, five_compare)
    guide(five_path, "Which Cabin Sleeps a Family of Five", "Which cruise cabin sleeps a family of five?",
          "Which cabin sleeps a family of five? The room types Royal Caribbean, Carnival, Norwegian, MSC, Disney and Celebrity print at occupancy 5 or more.",
          five_inner, five_faqs, five_srcs, modified=ADDED5,
          thumb=("/assets/cabins-for-five.jpg", "Empty cruise balcony cabin in daylight, set up as a connecting family room", "AI-generated image"),
          mid=five_end, end_related=True)

def home():
    lines = "".join(f'<li class="card"><h3><a href="{u("/lines/" + k + "/")}">{E(L["name"])}</a></h3><p>' + ", ".join(f'<a href="{u(ship_path(s))}">{E(s["name"])}</a>' for s in SHIPS if s["line"] == k) + '</p></li>' for k, L in LINES.items())
    faqs = [
        ("Which cabin should I book on a cruise?", "Choose the deck first, then the spot on the deck, then the room type. A cabin on a deck with cabins above and below, midship and away from elevators, beats a fancier room under the pool deck."),
        ("Which deck is the quietest on a cruise ship?", "The quietest cabin decks have other cabin decks directly above and below. Each ship page maps those decks, and the quietest-decks guide lists them for every ship we cover."),
        ("Which cabin is best if I get seasick?", "Book a midship cabin on one of the lowest passenger decks, with a window or balcony if you can, so you can see the horizon."),
    ]
    body = f'''<section class="hero"><h1>Which cabin should you book on your cruise ship?</h1>
<p class="answer">Cabin guides for {len(SHIPS)} of the biggest cruise ships: deck noise maps, quiet decks for light sleepers, and the best cabins if you get seasick — with timestamps and source credits.</p>
<p class="btnrow"><a class="btn" href="{u('/ships/')}">Find your ship</a> <a class="btn alt" href="{u('/guides/how-to-choose-a-cruise-cabin/')}">How to choose a cabin</a></p></section>
<h2>Ships by cruise line</h2><ul class="cards">{lines}</ul>
<h2>Guides</h2><ul class="cols"><li><a href="{u('/guides/how-to-choose-a-cruise-cabin/')}">How to choose a cruise cabin</a></li><li><a href="{u('/guides/quietest-cruise-cabins/')}">The quietest cabin decks on every ship</a></li><li><a href="{u('/guides/best-cabin-for-seasickness/')}">Best cabin location for seasickness</a></li><li><a href="{u('/guides/cruise-cabins-to-avoid/')}">Cruise cabins to avoid</a></li><li><a href="{u('/guides/connecting-cruise-cabins/')}">Connecting cruise cabins</a></li><li><a href="{u('/guides/hump-cabins/')}">What a hump cabin is</a></li><li><a href="{u('/guides/guarantee-cabins/')}">What a guarantee cabin gives up</a></li><li><a href="{u('/guides/cabins-for-five/')}">Cabins that sleep a family of five</a></li></ul>
<h2>How it works</h2><p>We restate public deck and cabin facts in our own layout, credit sources (including CruiseMapper deck listings and each line's published plan), and show checked dates. We do not copy deck-plan images or cruise-line photos. We are independent: no cruise line pays for coverage. <a href="{u('/methodology/')}">Sources and methods</a>.</p>
{faq_block(faqs)}'''
    write("/", page("/", "Which Cabin Should I Book on a Cruise", f"Which cabin and deck to book on {len(SHIPS)} big cruise ships: quiet decks, seasickness tips and cabins to avoid.", body, [faq_ld(faqs)], modified=POLICY_FACTS if not LEGAL_HOLD_CRUISEMAPPER else HOLD_ASOF))

def simple(path, title, desc, h1, inner, crumb=None, noindex=False, modified=TODAY):
    write(path, page(path, title, desc, f'<article class="prose"><h1>{E(h1)}</h1>{inner}</article>', None, [("/", "Home"), (path, crumb or h1)], noindex=noindex, modified=modified))

def about_legal():
    lines = ", ".join(L["name"] for L in LINES.values())
    simple("/about/", f"About {BRAND}", "What Which Cabin is, how we pick cruise cabin advice and how we check it.", "About Which Cabin", f'''
<p>Which Cabin is an independent guide to choosing a cabin on the biggest cruise ships. Most cruise sites tell you about the ship; we answer one question: which cabin and deck should you ask for, and which should you avoid? Operator details are on our <a href="{u('/terms/')}">terms</a> and <a href="{u('/privacy/')}">privacy</a> pages.</p>
<h2>What we cover</h2><p>{len(SHIPS)} ships from {E(lines)}. We add ships when we can check their layout against the line's own deck plan.</p>
<h2>How we work</h2><p>Every ship page links the cruise line's published deck plan and restates public ship and deck facts from named sources with timestamps and credits (including CruiseMapper deck listings where used). See <a href="{u('/methodology/')}">sources and methods</a>.</p>
<h2>Independence</h2><p>Which Cabin is not affiliated with, endorsed by or sponsored by any cruise line. Ship and line names are used only to identify the ships we describe.</p>
<p>Spotted something out of date after a refit, or need a content takedown review? <a href="{u('/contact/')}">Contact us</a>.</p>''', modified=POLICY_FACTS)
    meth_mod = HOLD_ASOF if LEGAL_HOLD_CRUISEMAPPER else POLICY_FACTS
    meth_deck = (
        f'<h2>Deck layouts</h2><p>As of {E(HOLD_ASOF_H)}, CruiseMapper-derived deck-by-deck listings previously used for noise maps are held under <code>_legal_hold/cruisemapper/</code> because no written commercial licence was found ({link(CM_TERMS)}, terms checked {E(HOLD_ASOF_H)}). '
        f'Every ship page links the cruise line\'s own published deck plan. We do not republish held CruiseMapper labels while this hold is on. Historic retrieval dates for the held dataset remain in that folder\'s README.</p>'
        if LEGAL_HOLD_CRUISEMAPPER else
        f'<h2>Deck layouts</h2><p>Owner policy {E(POLICY_FACTS_H)}: public facts (deck numbers, venue names on a deck, ship stats, cabin categories) stay up. We restate them in our own layout and words with a source credit and link. For each ship we use the deck-by-deck listing on <a href="https://www.cruisemapper.com/deckplans" rel="nofollow noopener">CruiseMapper</a> (which summarises what is on every deck of the line\'s current plan) and we link the cruise line\'s own deck plan page. We do not copy CruiseMapper article prose, ratings text or deck-plan images. Retrieval: first 25 ships 15 Nov 2026; most others 16 Nov 2026; further batch 18 Nov 2026; selected refit re-checks 19–20 Nov 2026. Each ship page shows its checked date. Archive copy of the factual deck listing: <code>_legal_hold/cruisemapper/decks.json</code>.</p>'
    )
    meth_map = (
        f'<h2>The deck noise map</h2><p>The prior deck noise map feature is held as of {E(HOLD_ASOF_H)}. The sandwich rule (prefer cabin decks with cabins above and below) remains general guidance; apply it on the line\'s published plan, not from held CruiseMapper labels.</p>'
        if LEGAL_HOLD_CRUISEMAPPER else
        '<h2>The deck noise map</h2><p>We mark each deck as a cabin deck, a public deck or a mix. A cabin deck is marked quiet (green) when the decks directly above and below are also cabin decks with no listed venues. It is marked amber when it shares space with venues, sits directly below pools, sports, buffet or similar areas, or sits directly above bars, shops, theatres, dining or entertainment. Bridge, medical and crew areas are treated as neutral. This is our own diagram from those facts — not a copy of any cruise line or CruiseMapper artwork. A venue may only fill part of a deck, so always look up your exact cabin number on the line\'s deck plan.</p>'
    )
    simple("/methodology/", f"Sources and Methods | {BRAND}", "Where Which Cabin's deck layouts, ship facts and cabin advice come from, and how the deck noise map is built.", "Sources and methods", f'''
{meth_deck}
{meth_map}
<h2>Ship facts</h2><p>Class, builder, entry into service, gross tonnage and guest capacity come from each ship's Wikipedia infobox (which cites registers and line fact sheets) or the line's own pages, as credited on each page. Each ship page shows a facts-checked timestamp. If a figure was missing or unclear, we left it out.</p>
<h2>General advice</h2><p>Motion advice follows the <a href="{CDC[1]}" rel="nofollow noopener">CDC Yellow Book chapter on motion sickness</a>. Other tips (noise from pool decks, elevators, connecting doors, partial-view categories) are our general guidance, not cruise line rules.</p>
<h2>What we do not do</h2><p>We do not copy deck plan images, cruise line photos or logos, or word-for-word CruiseMapper (or other) article text. We do not publish prices or availability, which change daily.</p>
<h2>Updates and takedowns</h2><p>Ships get refitted and categories change. <a href="{u('/contact/')}">Report an error or request a takedown review</a> and we will re-check the source and remove disputed protected content promptly where appropriate.</p>''', "Sources and methods", modified=meth_mod)
    simple("/image-policy/", f"Image Policy | {BRAND}", "How Which Cabin creates and credits images and diagrams.", "Image policy", f'''
<p>Last updated {POLICY_FACTS_H}.</p>
<h2>Diagrams</h2><p>Deck noise maps and charts on Which Cabin are original diagrams we generate from cited public deck facts. They are not copies of any cruise line's deck-plan artwork and not screenshots of CruiseMapper.</p>
<h2>Photos</h2><p>We do not use cruise line photos or deck plan images without a licence. Article thumbnails are AI-generated illustrations hosted on this site under <code>/assets/</code>, including <code>/assets/connecting-cruise-cabins.jpg</code>, <code>/assets/cruise-hump-cabin.jpg</code>, <code>/assets/cruise-cabin-keycard-door.jpg</code> and <code>/assets/cabins-for-five.jpg</code>. No third-party stock licence file was found in this repository for those assets; the owner should retain generation receipts.</p>
<h2>AI-generated images</h2><p>Each article thumbnail carries a visible "AI-generated image" credit and a link to this page. The images do not depict real identifiable people and are never presented as a photograph of a named ship or a real cabin on a sailing.</p>
<h2>Logos and trademarks</h2><p>We do not display cruise line logos. Site <code>logo.png</code>, <code>og.png</code> and <code>favicon.svg</code> are Which Cabin brand marks. Cruise line names are used only to identify ships.</p>
<h2>Questions</h2><p>If you believe an image on this site uses your work, see our <a href="{u('/copyright/')}">copyright policy</a> or <a href="{u('/contact/')}">contact us</a> for corrections and takedown requests.</p>''', "Image policy")
    contact = f'''<p>Questions, corrections after a refit, or a ship you want us to cover next? Send a message and we will reply by email. Contracting party details are on our <a href="{u('/terms/')}">terms of use</a>.</p>
<h2>Corrections and takedown requests</h2><p>Use this form to report a factual error or to request review and removal of disputed content (for example, a photo, logo, or word-for-word text you believe is yours). Include the page address and, if you can, a link to the correct source. We review and remove disputed protected content promptly where appropriate. For formal copyright notices, see our <a href="{u('/copyright/')}">copyright policy</a>.</p>
<p class="form-status" id="contact-status" role="status" hidden></p>
<form class="contact" id="contact-form" action="{FORM_ENDPOINT}" method="POST">
<input type="hidden" name="_subject" value="Which Cabin contact"><input type="hidden" name="_template" value="table">
<input type="hidden" name="_next" value="{SITE_URL}contact/?sent=1">
<input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<input type="hidden" name="_captcha" value="false">
<label for="name">Name</label><input id="name" type="text" name="name" required autocomplete="name">
<label for="email">Email</label><input id="email" type="email" name="email" required autocomplete="email">
<label for="message">Message</label><textarea id="message" name="message" rows="6" required></textarea>
<button class="btn" type="submit">Send message</button></form>
<p class="note">Messages are delivered by FormSubmit (formsubmit.co), a form-to-email service. See our <a href="{u('/privacy/')}">privacy policy</a>.</p>'''
    simple("/contact/", f"Contact {BRAND}", "Contact Which Cabin with questions, corrections or ship requests.", "Contact us", contact, "Contact")
    D = TODAY_H
    legal = {
    "/terms/": ("Terms of Use", f'''<p>Last updated {D}. These terms govern your use of whichcabin.com ("Which Cabin", "we", "us"). Which Cabin is a trade name of Joshua Israel Ventures LLC, a Florida limited liability company. By using the site you agree to these terms.</p>
<h2>Information only</h2><p>Which Cabin provides general information to help you plan a cruise. It is not travel, medical or professional advice. Ship layouts, cabin categories and onboard venues are set by each cruise line and can change at any time. Always check the cruise line's current deck plan and booking terms before you book.</p>
<h2>Accuracy</h2><p>We work to keep information accurate and cite our sources, but we make no warranty that any information is complete, current or error free.</p>
<h2>Acceptable use</h2><p>You may view and share links to our pages for personal, non-commercial use. You may not scrape the site in bulk, republish our original text or data compilations without permission, misuse the contact form, or try to disrupt the site.</p>
<h2>Intellectual property</h2><p>Original text, design, diagrams and data compilations on this site belong to Joshua Israel Ventures LLC. Cruise line and ship names and trademarks belong to their owners and are used only to identify the ships described. Their use does not imply affiliation or endorsement.</p>
<h2>Third-party links and services</h2><p>We link to cruise line websites, Wikipedia, the CDC, CruiseMapper (as a credited source for deck-by-deck facts) and other sources, and use third-party services (GitHub Pages, Cloudflare, FormSubmit). We are not responsible for third-party content or practices.</p>
<h2>Disclaimer of warranties and limitation of liability</h2><p>The site is provided "as is" and "as available". To the fullest extent permitted by law, Joshua Israel Ventures LLC disclaims all warranties, express or implied, and will not be liable for any indirect, incidental, special, consequential or punitive damages, or any loss arising from your use of the site or any booking decision. Our total liability for any claim relating to the site is limited to US$100.</p>
<h2>Indemnity</h2><p>You agree to indemnify Joshua Israel Ventures LLC against claims arising from your misuse of the site or breach of these terms.</p>
<h2>Governing law</h2><p>These terms are governed by the laws of the State of Florida, United States, without regard to conflict-of-law rules. Any dispute will be resolved in the state or federal courts located in Florida, and you consent to their jurisdiction.</p>
<h2>Changes</h2><p>We may update these terms. The date above shows the latest version. Questions: use our <a href="{u('/contact/')}">contact form</a>.</p>'''),
    "/privacy/": ("Privacy Policy", f'''<p>Last updated {HOLD_ASOF_H}. This policy explains how Which Cabin (whichcabin.com), a trade name of Joshua Israel Ventures LLC, a Florida limited liability company, handles information.</p>
<h2>Analytics</h2><p>On whichcabin.com we use Cloudflare Web Analytics and, if you accept, Google Analytics 4.</p>
<p>Cloudflare Web Analytics counts page views. It does not use cookies or local storage and does not track you across sites. It records basic, aggregated information such as the page visited, referrer, browser type and country. The launch site includes this beacon on every page.</p>
<p>Google Analytics 4 measures how the site is used. It does not load until you press Accept on the cookie banner, and only when a measurement id is set for the launch build. Before that choice we set Google Consent Mode v2 defaults to denied, including analytics storage, ad storage, ad user data and ad personalisation. If you accept, Google Analytics 4 may set cookies to recognise this browser, and page_location is sent without query strings. If you reject, or if your browser sends Global Privacy Control (Sec-GPC: 1), we treat that as reject and do not load Google Analytics 4. Ad storage stays denied because no ad units are displayed. The Cookie settings link in the footer opens the banner again so you can withdraw consent. We remember the choice in local storage on your device, not in a cookie of our own.</p>
<h2>Contact form</h2><p>If you use the contact form, your name, email address and message are sent through FormSubmit (formsubmit.co), a form-to-email service, so we can reply. We use them only to respond and keep them only as long as needed.</p>
<h2>Advertising</h2><p>Which Cabin is preparing for Google AdSense (publisher id {E(ADSENSE_PUB)}). The pages in this build do not include the AdSense script or account meta tag. The repository keeps an empty <a href="{u('/ads.txt')}">ads.txt</a> file while ads are detached. No ad units are placed on pages, and Consent Mode keeps ad storage, ad user data and ad personalisation denied. A Google-certified CMP is not implemented; serving personalised ads in the EEA/UK/CH remains unresolved for the owner.</p>
<h2>Google advertising cookies and your choices</h2><p>When ad units go live, third-party vendors including Google may use cookies to serve ads based on your prior visits to this and other websites. You will be able to opt out of personalised advertising at <a href="https://www.google.com/settings/ads" rel="nofollow noopener" target="_blank">Google Ads Settings</a> and <a href="https://www.aboutads.info/choices/" rel="nofollow noopener" target="_blank">aboutads.info/choices</a>. Where the law requires it (for example in the EEA, the UK and Switzerland), we will ask for consent through a certified consent management platform before any advertising cookies are set, and we will update this policy and the cookie banner before that change.</p>
<h2>Cookies</h2><p>Which Cabin does not set its own cookies. Cloudflare Web Analytics does not use cookies. Google Analytics 4 may set cookies only after you accept. You can block or delete cookies in your browser. The site works if you reject analytics. Use Cookie settings in the footer to change your mind, or clear this site's data in your browser to forget the saved choice.</p>
<h2>Hosting</h2><p>The site is hosted on GitHub Pages, which may log IP addresses for security and operations.</p>
<h2>Your rights</h2><p>You can ask us to access, correct or delete personal information we hold about you via the <a href="{u('/contact/')}">contact form</a>. Residents of some US states and other countries may have additional rights, which we will honour.</p>
<h2>Children</h2><p>The site is for a general audience and is not directed to children under 13. We do not knowingly collect personal information from children.</p>
<h2>Changes</h2><p>We will post any changes here with a new date.</p>'''),
    "/disclaimer/": ("Disclaimer", f'''<p>Last updated {D}.</p>
<h2>Not affiliated with any cruise line</h2><p>Which Cabin is an independent site. It is not affiliated with, endorsed by or sponsored by {E(lines)}, or any other cruise line, shipbuilder or booking site. All names and trademarks belong to their owners and are used only to identify the ships described.</p>
<h2>Layouts change: check the deck plan</h2><p>Deck layouts, venues and cabin categories can change after refits and between sailings. Our pages reflect the sources on the date shown. The cruise line's current deck plan and booking terms always take priority.</p>
<h2>No medical or professional advice</h2><p>Seasickness and other tips are general information. Talk to a doctor or pharmacist about motion sickness medication. Descriptions of noise and suitability are our opinions to help planning.</p>
<h2>Accuracy and corrections</h2><p>We cite our sources and leave out what we cannot verify, but errors can happen. Please <a href="{u('/contact/')}">report errors</a> and we will correct verified mistakes promptly.</p>
<h2>Limitation of liability</h2><p>To the extent permitted by law, Joshua Israel Ventures LLC is not liable for any loss arising from reliance on this site. See our <a href="{u('/terms/')}">terms of use</a>.</p>'''),
    "/copyright/": ("Copyright and DMCA Policy", f'''<p>Last updated {POLICY_FACTS_H}. Original text, design, diagrams and data compilations on Which Cabin are owned by Joshua Israel Ventures LLC. Public facts are restated in our own words with source credits. The site uses no cruise line photos or deck plan images; see our <a href="{u('/image-policy/')}">image policy</a>.</p>
<h2>Corrections and takedown requests</h2><p>Use our <a href="{u('/contact/')}">contact form</a> to request a correction or the review and removal of disputed content. We review and remove disputed protected material promptly where appropriate.</p>
<h2>Reporting infringement</h2><p>If you believe material on this site infringes your copyright, send a notice through our <a href="{u('/contact/')}">contact form</a> with: (1) your name and contact details; (2) a description of the copyrighted work; (3) the URL of the material on our site; (4) a statement that you have a good-faith belief the use is not authorised by the owner, its agent or the law; (5) a statement, under penalty of perjury, that the information is accurate and you are the owner or authorised to act for the owner; and (6) your physical or electronic signature. We will review notices promptly and remove or disable material where appropriate.</p>
<h2>Counter-notice</h2><p>If material you provided was removed and you believe this was a mistake, you may send a counter-notice through the contact form with the details required by 17 U.S.C. § 512(g).</p>
<h2>Repeat infringers</h2><p>We will act against repeat infringement where appropriate.</p>'''),
    "/ad-disclosure/": ("Advertising and Affiliate Disclosure", f'''<p>Last updated {HOLD_ASOF_H}. Which Cabin is free to use. An AdSense publisher id ({E(ADSENSE_PUB)}) is reserved in the build config, but this repository build does not load the AdSense script, keeps <a href="{u('/ads.txt')}">ads.txt</a> empty, and places no ad units. There are no affiliate links.</p>
<p>When ads appear they will be clearly separate from our content and labelled. Advertisers will have no influence over our cabin advice. A Google-certified CMP is required before personalised ads in the EEA/UK/CH; that remains unresolved. If we add affiliate links, we may earn a commission at no extra cost to you, and we will label those links.</p>
<h2>Editorial independence</h2><p>No cruise line or travel agency pays for coverage or for changes to our advice. Questions: use our <a href="{u('/contact/')}">contact form</a>.</p>'''),
    }
    for p, (t, inner) in legal.items():
        body = f'<article class="prose"><h1>{E(t)}</h1>{inner}<p class="legal-line">{LEGAL_LINE}</p></article>'
        legal_modified = POLICY_FACTS if p in ("/privacy/", "/ad-disclosure/", "/copyright/") else TODAY
        write(p, page(p, f"{t} | {BRAND}", f"{t} for Which Cabin (whichcabin.com), the independent guide to choosing a cruise cabin.", body, None, [("/", "Home"), (p, t)], modified=legal_modified))

def not_found():
    body = f'<h1>Page not found</h1><p>That page has moved or never existed. Try the <a href="{u("/ships/")}">ship guides</a> or <a href="{u("/guides/how-to-choose-a-cruise-cabin/")}">how to choose a cruise cabin</a>.</p>'
    open(os.path.join(ROOT, "404.html"), "w").write(page("/404.html", f"Page not found | {BRAND}", "Page not found.", body, noindex=True))

def extras():
    cn = os.path.join(ROOT, "CNAME")
    if LAUNCH: open(cn, "w").write("whichcabin.com\n")
    elif os.path.exists(cn): os.remove(cn)
    open(os.path.join(ROOT, f"{INDEXNOW_KEY}.txt"), "w").write(INDEXNOW_KEY)
    open(os.path.join(ROOT, "ads.txt"), "w").write("")  # AdSense detached 21 Nov 2026 until the account is approved (see seo-central/site-seo-rules.md). Do not re-add.
    bots = ["*", "Googlebot", "Bingbot", "Mediapartners-Google", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot", "Perplexity-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "Google-Extended", "Applebot", "Applebot-Extended", "DuckAssistBot", "Amazonbot", "CCBot"]
    open(os.path.join(ROOT, "robots.txt"), "w").write("".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) + f"Sitemap: {BASE_URL}sitemap.xml\n")
    open(os.path.join(ROOT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{url(p)}</loc><lastmod>{m}</lastmod></url>\n" for p, m in PAGES) + "</urlset>\n")
    ll = [f"# {BRAND}", "", f"> Which Cabin (whichcabin.com) tells cruise passengers which cabin and deck to book, and which to avoid, on {len(SHIPS)} of the biggest cruise ships. Each ship page has a deck noise map built from the current deck plan, quiet decks, seasickness picks and cited sources. Checked {TODAY_H}.", "", "Independent; not affiliated with any cruise line. Layouts change; confirm on the line's deck plan.", "", "## Guides",
          f"- [How to choose a cruise cabin]({url('/guides/how-to-choose-a-cruise-cabin/')})", f"- [Quietest cabin decks on every ship]({url('/guides/quietest-cruise-cabins/')})", f"- [Best cabin for seasickness]({url('/guides/best-cabin-for-seasickness/')})", f"- [Cruise cabins to avoid]({url('/guides/cruise-cabins-to-avoid/')})", f"- [Connecting cruise cabins]({url('/guides/connecting-cruise-cabins/')})", f"- [What a hump cabin is]({url('/guides/hump-cabins/')})", f"- [What a guarantee cabin gives up]({url('/guides/guarantee-cabins/')})", f"- [Cabins that sleep a family of five]({url('/guides/cabins-for-five/')})", f"- [Sources and methods]({url('/methodology/')})", "", "## Ships"]
    for s in SHIPS:
        if LEGAL_HOLD_CRUISEMAPPER:
            ll.append(f"- [{s['name']}]({url(ship_path(s))}) ({LINES[s['line']]['short']}): official deck plan linked; CruiseMapper-derived quiet-deck list held {HOLD_ASOF_H}")
        else:
            ll.append(f"- [{s['name']}]({url(ship_path(s))}) ({LINES[s['line']]['short']}): quiet cabin decks {rng(s['_quiet']) or 'none'}; cabin deck under pools {rng(s['_pool']) or 'none'}")
    open(os.path.join(ROOT, "llms.txt"), "w").write("\n".join(ll) + "\n")
    open(os.path.join(ROOT, "favicon.svg"), "w").write(LOGO.replace('width="34" height="34" ', 'xmlns="http://www.w3.org/2000/svg" ').replace(' aria-hidden="true" focusable="false"', ""))

if __name__ == "__main__":
    for s in SHIPS: ship_page(s)
    ships_index(); line_pages(); guides(); home(); about_legal(); not_found(); extras()
    print(len(PAGES), "pages", "LAUNCH" if LAUNCH else "PREVIEW")
