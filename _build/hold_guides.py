"""Held replacements for CruiseMapper-derived guide tables (LEGAL_HOLD_CRUISEMAPPER)."""


def write_core(g):
    """g is the build module globals/namespace (module or dict-like with callables)."""
    E = g["E"]
    u = g["u"]
    link = g["link"]
    SHIPS = g["SHIPS"]
    LINES = g["LINES"]
    HOLD_ASOF = g["HOLD_ASOF"]
    HOLD_ASOF_H = g["HOLD_ASOF_H"]
    CM_TERMS = g["CM_TERMS"]
    CDC = g["CDC"]
    ship_by = g["ship_by"]
    ship_path = g["ship_path"]
    guide = g["guide"]
    ADDED = g["ADDED"]

    ex = ship_by("symphony-of-the-seas")
    worked = (
        f'<h2>Worked example: {E(ex["name"])}</h2><p>Open <a href="{u(ship_path(ex))}">{E(ex["name"])}</a> for timestamped facts, then use the '
        f'<a href="{E(ex["official"])}" rel="nofollow noopener" target="_blank">official deck plan</a> to confirm what sits above and below a cabin. '
        f"Ship-specific quiet-deck numbers previously derived from CruiseMapper are held as of {E(HOLD_ASOF_H)}.</p>"
    )
    choose_deck_p = (
        "Look at what is directly above and below the deck on the cruise line's published plan. "
        "The best cabin decks are sandwiched between other cabin decks. Avoid decks under pools/sports/buffets or over theatres/casinos/promenades. "
        f'Our <a href="{u("/guides/quietest-cruise-cabins/")}">quietest decks</a> page explains the hold on the prior ship-by-ship table.'
    )
    guide(
        "/guides/how-to-choose-a-cruise-cabin/",
        "Which Cruise Cabin Should I Book",
        "How to choose a cruise cabin",
        "How to choose a cruise cabin: pick the deck first, then the spot on the deck, then the room type. Quiet decks, seasickness, views and the cabins to avoid.",
        f"""
<div class="answer"><p><strong>Short answer:</strong> choose the deck first, then the position on the deck, then the room type. A cabin on a deck with cabins above and below, midship and away from elevators, beats a fancier room under the pool deck.</p></div>
<h2>1. Choose the deck</h2><p>{choose_deck_p}</p>
<h2>2. Choose the spot on the deck</h2><ul><li><strong>Midship</strong> moves least in a swell and is close to the main elevators.</li><li><strong>Forward</strong> cabins feel the most pitching; the CDC advises avoiding the bow if you are prone to motion sickness. The lowest forward cabins are also close to the bow thrusters and anchor gear.</li><li><strong>Aft</strong> cabins can have wide wake views from corner balconies, and are often quiet at night, but some ships have more vibration at the stern.</li><li>Avoid cabins beside elevator lobbies, stair landings, laundry rooms and service doors (unlabelled blocks on the deck plan) if you are a light sleeper.</li></ul>
<h2>3. Choose the room type</h2><ul><li><strong>Interior:</strong> cheapest and darkest, good for sleep. Some ships sell virtual-window or promenade-view interiors.</li><li><strong>Oceanview:</strong> a window, which helps with seasickness because you can see the horizon.</li><li><strong>Balcony:</strong> private outdoor space. Read the category: inward-facing, promenade-view and partial-view balconies cost less but give a different view.</li><li><strong>Suites and ship-within-a-ship areas</strong> (The Haven, MSC Yacht Club, The Retreat, Disney Concierge) add space and private areas.</li></ul>
<p>If five people need one cabin, the room type is an occupancy question before it is a view question. The <a href="{u('/guides/cabins-for-five/')}">family-of-five guide</a> lists only the categories each line's own page prints at 5 guests or more.</p>
<h2>4. Check the category name for warnings</h2><p>Lines flag compromises in the category name or on the deck plan legend: "partial view", "obstructed view", "inward facing", "promenade view".</p>
<h2>5. Guarantee cabins</h2><p>A guarantee fare means the line picks your cabin within a category. It is cheaper, but you cannot choose the deck, so it is a poor bet for light sleepers or anyone prone to seasickness.</p>
{worked}
<h2>Ship-by-ship guides</h2><p>See the <a href="{u('/ships/')}">full list of ship guides</a>.</p>""",
        [
            ("What is the best location for a cruise cabin?", "Midship, on a deck with cabin decks directly above and below, and away from elevators and service doors."),
            ("Is it better to be on a high or low deck on a cruise ship?", "Lower decks move less in rough seas. The deck directly under the pool deck is the one to avoid if you sleep lightly — confirm on the official plan."),
            ("Are aft cabins good on a cruise?", "Aft cabins can have large wake-view balconies and are often quieter at night. Some ships have more vibration at the stern than midship."),
            ("Should I book a guarantee cabin?", "Only if price matters more than location. With a guarantee fare the line assigns the cabin."),
        ],
        [CDC] + [(f'{LINES[s["line"]]["name"]}: {s["name"]} deck plans', s["official"]) for s in SHIPS[:3]],
        modified=HOLD_ASOF,
    )

    guide(
        "/guides/best-cabin-for-seasickness/",
        "Which Cabin Is Best for Seasickness",
        "Best cruise cabin location for seasickness",
        "The best cruise cabin for seasickness is low and midship with a view of the horizon. CDC guidance plus how to confirm decks on official plans.",
        f"""
<div class="answer"><p><strong>Short answer:</strong> book a cabin midship on one of the lowest passenger decks, with a window or balcony if you can.</p></div>
<h2>Why low and midship</h2><p>A ship pitches around its middle, so the ends move most and the middle least. The CDC's guidance on motion sickness lists avoiding the locations of maximum motion, such as the bow of a ship, and getting a visual horizon reference among the behavioural countermeasures.</p>
<h2>Window or no window?</h2><p>An oceanview or balcony cabin lets you see the horizon; an interior cabin does not.</p>
<h2>Confirm on the official plan</h2>
<p>Ship-by-ship lowest-cabin-deck lists previously derived from CruiseMapper deck labels are held as of {E(HOLD_ASOF_H)}. Open each <a href="{u('/ships/')}">ship page</a> for the cruise line's published deck plan link, then pick a low midship cabin there.</p>
<h2>Other things that help</h2><p>Medication and behavioural tips are covered in the CDC's guidance. This page is general information, not medical advice.</p>""",
        [
            ("Where should I book a cabin if I get seasick?", "Midship on the lowest passenger decks, ideally with a window or balcony so you can see the horizon."),
            ("Is an aft cabin bad for seasickness?", "Aft is better than forward but usually worse than midship."),
            ("Do balcony cabins help with seasickness?", "They can. A balcony or window gives a horizon reference."),
        ],
        [CDC],
        modified=HOLD_ASOF,
    )

    guide(
        "/guides/cruise-cabins-to-avoid/",
        "Which Cruise Cabins Should I Avoid",
        "Cruise ship cabins to avoid",
        "Which cruise cabins to avoid: under the pool deck, over the theatre or nightclub, forward low decks, next to elevators, connecting doors and partial views.",
        f"""
<div class="answer"><p><strong>Short answer:</strong> avoid cabins directly under a pool, sports or buffet deck, directly over a theatre, casino or promenade, low and forward near the thrusters, beside elevators or service doors, and any category labelled partial or obstructed view.</p></div>
<ol class="steps"><li><strong>Under the pool or Lido deck.</strong> Confirm on the official deck plan which cabin deck sits under the pools.</li>
<li><strong>Over the theatre, casino, nightclub or promenade.</strong> These stay busy late.</li>
<li><strong>Under the running track or sports court.</strong> Footsteps and ball games overhead.</li>
<li><strong>Low and forward.</strong> Closest to the bow thrusters and anchor gear.</li>
<li><strong>Next to elevators, stair landings and crew doors.</strong> More foot traffic and door noise.</li>
<li><strong>Connecting cabins</strong> if you are not travelling with the people next door.</li>
<li><strong>Partial or obstructed view.</strong> Read the category name.</li>
<li><strong>Inward-facing or promenade-view balconies</strong> if you want a sea view.</li></ol>
<aside class="legal-hold" role="note"><h2>Ship-by-ship under-pool list held</h2>
<p>The previous table of cabin decks under pools was built from CruiseMapper deck labels and is withheld as of {E(HOLD_ASOF_H)}. Confirm overhead neighbours on each line's published deck plan via the <a href="{u('/ships/')}">ship guides</a>.</p></aside>""",
        [
            ("Which cabin is the worst on a cruise ship?", "For most people, a cabin directly under the pool deck or directly above a nightclub or theatre."),
            ("Are cabins near the elevator bad?", "They are convenient but get more foot traffic and noise."),
            ("What does obstructed view mean on a cruise?", "Something, usually a lifeboat or structure, blocks some of the window or balcony view."),
        ],
        [CDC] + [(f'{LINES[s["line"]]["name"]}: {s["name"]} deck plans', s["official"]) for s in SHIPS[6:9]],
        modified=HOLD_ASOF,
    )

    rows = "".join(
        f'<tr><td><a href="{u(ship_path(s))}">{E(s["name"])}</a></td><td>{E(LINES[s["line"]]["short"])}</td>'
        f'<td><a href="{E(s["official"])}" rel="nofollow noopener" target="_blank">Official deck plan</a></td><td>Held {E(HOLD_ASOF_H)}</td></tr>'
        for s in SHIPS
    )
    guide(
        "/guides/quietest-cruise-cabins/",
        "Which Cruise Cabin Decks Are Quietest",
        "The quietest cabin decks on every big cruise ship",
        f"How to find quiet cabin decks on {len(SHIPS)} ships using official deck plans. Prior CruiseMapper-derived table held {HOLD_ASOF_H}.",
        f"""
<div class="answer"><p><strong>Short answer:</strong> the quietest cabins are usually on decks that have other cabin decks directly above and below. The prior ship-by-ship quiet-deck table was built from CruiseMapper labels and is held as of {E(HOLD_ASOF_H)}. Use each line's official deck plan (linked below).</p></div>
<aside class="legal-hold" role="note"><h2>Quiet-deck table held</h2>
<p>Held dataset: <code>_legal_hold/cruisemapper/decks.json</code>. Terms checked {E(HOLD_ASOF_H)}: {link(CM_TERMS)}. No written commercial licence found in-repo.</p></aside>
<div class="tablewrap"><table class="list"><thead><tr><th scope="col">Ship</th><th scope="col">Line</th><th scope="col">Official deck plan</th><th scope="col">Quiet-deck list</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>How to check without the held table</h2><p>On the cruise line's published plan, find cabin decks with cabins (not pools or nightlife) immediately above and below. See <a href="{u('/methodology/')}">sources and methods</a>.</p>""",
        [
            ("What is the quietest cabin on a cruise ship?", "A midship cabin on a deck with cabin decks directly above and below, away from elevators and connecting doors."),
            ("Are higher decks quieter on a cruise ship?", "Not automatically. The top cabin deck is often directly under the pool or sports deck."),
        ],
        [CM_TERMS] + [(f'{LINES[s["line"]]["name"]}: {s["name"]} deck plans', s["official"]) for s in SHIPS[:6]],
        modified=HOLD_ASOF,
    )

    return {
        "/guides/how-to-choose-a-cruise-cabin/",
        "/guides/best-cabin-for-seasickness/",
        "/guides/cruise-cabins-to-avoid/",
        "/guides/quietest-cruise-cabins/",
    }
