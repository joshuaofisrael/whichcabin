# Legal hold: CruiseMapper-derived deck listings

**Status:** held as of 2027-01-01 pending written commercial rights review.  
**Flag:** `LEGAL_HOLD_CRUISEMAPPER` (default `true` in `_build/build.py`). Set to `false` only after counsel/owner confirms written commercial rights.

## What is held here

- `decks.json` — deck numbers, labels and CruiseMapper URLs previously used by `_build/build.py` to build deck noise maps, quiet-deck tables and ship/line tips that depended on those labels.
- Historic retrieval notes (see repo README / methodology): labels retrieved 15–20 Nov 2026 from CruiseMapper deck-plan indexes. Raw HTML caches were stated to live outside this repo (`/workspace/new-sites/whichcabin/raw/cm`) and are not present here.

## Why

CruiseMapper Terms of Use (https://www.cruisemapper.com/terms-of-use, checked 2027-01-01) reserve IP, limit use to personal non-commercial caching, and prohibit commercial reproduction and systematic/automated data collection without express written consent. No written commercial licence was found in this repository.

## Reversible restore

1. Obtain written commercial rights (owner/counsel).
2. Set `LEGAL_HOLD_CRUISEMAPPER=false` when running the builder, or flip the default in `_build/build.py`.
3. Rebuild with `python3 _build/build.py --launch` (do not deploy without owner approval).

Do not delete this folder. Do not republish held labels disguised as independent research.
