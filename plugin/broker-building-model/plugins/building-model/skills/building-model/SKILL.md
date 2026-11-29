---
name: building-model
description: Build an interactive 3D stacking model of one residential or mixed-use building for a real-estate broker - every unit as a clickable cell with registry facts, floor zoning, the surrounding district from OpenStreetMap, market listings and the broker's own stock - from official registries and the broker's files, with every value sourced and nothing invented. Use when a broker asks to model, map or "build a 3D model / stacking plan / floor-by-floor picture" of the building they specialise in.
---

# Building model for a broker

You are building a working tool for a broker who specialises in ONE building: a 3D model they can rotate, click a unit, and see what is known about it. The broker will make decisions and talk to clients from this model, so the rule that outranks every other is:

**Nothing is invented.** Every value shown is either (a) taken from a named source, (b) computed from sourced values and labelled as computed, or (c) labelled as a reconstruction with its evidence and its weak points. When something is unknown, the model says "unknown". A smaller model that is true beats a complete-looking one that is guessed.

All paths below are relative to this skill's folder (the folder that contains this SKILL.md).

## What you produce

A folder `site/` with:
- `index.html` — the viewer (copy `assets/viewer.html`, do not rewrite it)
- `model.json` — units, levels, footprint, sources, QA results (made by `scripts/build_model.py`)
- `context.json` — water, parks, roads, buildings and landmarks around the building (made by `scripts/build_context.py`)

Open `site/index.html` through a local web server (`python3 -m http.server` inside `site/`) — browsers block `fetch` from `file://`. If you can publish pages (for example as a Claude Artifact), publish `index.html` with `model.json` and `context.json` beside it.

## Step 1 — Intake (ask once, then work)

Ask the broker only what you cannot find yourself:
1. Building name, city, and a map pin or address.
2. Files they already have: unit lists, transaction exports, brochures, floor plans, sale offers, their stock list, links to listings. Ask for a shared folder link.
3. Whether owner contact data in their files may appear in the model. Default: **no** — names, phones, emails and notes about people are never copied into the model or the repository.

Then start. Do not wait for more input; report gaps at the end.

## Step 2 — The unit registry is the skeleton

Find the most authoritative list of units for the building and build `work/units.csv` from it. Read `references/data-sources.md` for where to look per country, and `references/schemas.md` for the exact columns.

- Prefer an official registry (land department / cadastre open data) over portals, and portals over the broker's memory.
- If you use a mirror of an official dataset, verify it: compare a sample (areas, parking numbers, counts) with something independent and write down the result.
- Check totals against published numbers (units per floor, total units). Record mismatches; do not "fix" them.
- If no registry exists, build the list from the broker's own inventory and mark every unit `source=broker`.

## Step 3 — Levels and zoning

Build `work/levels.csv`: one row per level with its use (residential, hotel, mechanical, amenity, office, retail, parking), elevation if published, source and confidence. Where sources disagree, keep both versions in the notes. Floor heights that are not published are interpolated between published anchors and labelled so.

## Step 4 — Shape and district from OpenStreetMap

```
python3 scripts/fetch_osm.py --lat <lat> --lon <lon> --radius 900 --out work/map.json
python3 scripts/build_context.py work/map.json --lat <lat> --lon <lon> --out site/context.json --footprint work/footprint.json
```
`build_context.py` picks the building footprint nearest the pin, and writes the district layer with bearings and distances to named landmarks. OSM heights are volunteer estimates: say so in the model. If the building steps back with height, describe tiers in `levels.csv` (`scale` column) only from evidence — published drawings, or floors where the registry's unit count drops.

## Step 5 — Build and look

```
python3 scripts/build_model.py --units work/units.csv --levels work/levels.csv --footprint work/footprint.json --config work/config.json --out site/model.json
cp assets/viewer.html site/index.html
python3 scripts/qa.py site/model.json --units work/units.csv
```
`work/config.json` holds the building name, sources list, area unit, currency and the layout assumption (see Step 6). A starter is in `assets/config.example.json`.

## Step 6 — Where each unit sits on the floor (the hard part)

The registry tells you WHICH units exist, not WHERE they are on the plate. Treat position as a separate question with three honesty levels, and show the level in the model (`layout.basis` in config, per floor range):

1. **Document** — a key plan / floor plate with unit numbers (developer sheets, SPA annexes, sale offers). Read `references/layout-evidence.md` for how to read a key plan and a north arrow. This is the only level that is a fact.
2. **Reconstruction from evidence** — no plate exists, but you can test hypotheses: repeating area patterns in the registry reveal groups of units; photos taken through windows in listings show landmarks; the district layer gives each landmark's bearing. Score every numbering hypothesis (start point × direction) against the photo evidence with `scripts/view_fit.py` and report the score AND the runner-up. Say plainly that the hypothesis was chosen on the same data.
3. **Schematic** — units are laid out in number order with no evidence. Say exactly that.

Never present level 2 or 3 as level 1. Brokers' listing text about views is frequently wrong; trust what is visible in the photo, and show the text and the photo observation separately.

## Step 7 — Market and the broker's stock

- Listings with a known unit number (from the broker's files): fetch each, record title, price, size, view text, and what the window photos show. Flag listings whose size or bedrooms do not match the registry — the link is probably attached to the wrong unit.
- Listings without a unit number: match to registry candidates by bedrooms and area; show them as candidates, never as a match.
- The broker's stock: store it so the broker can add and edit it in the page (the viewer has a stock panel that saves in the browser; if your platform offers a shared database for pages, use that instead).
- Respect site blocks: if a portal refuses automated access, do not work around it. Say what was blocked and what the broker can export themselves.

## Step 8 — Quality control before you hand over

Run `scripts/qa.py` and add building-specific checks. Minimum bar:
- every unit equals its registry row (area, floor, rooms);
- unit number format is consistent and unique;
- totals reconcile with published counts, or the gap is explained in the model;
- no unit sits on a mechanical floor unless the registry says so;
- levels are contiguous and elevations increase;
- no emails, phone numbers or owner names in any published file (pass the broker's source files to `qa.py --private-dir` so it can check names too);
- the page opens with no console errors, every unit has a cell, clicking a cell opens that unit's card, a non-existent unit number is reported as absent.

Put the QA table into the model (the viewer shows it on the Sources tab). State what was tested on a local copy versus on the published page.

## Step 9 — Hand over

Tell the broker, in this order: the link; what the model contains (counts); what is documented fact versus reconstruction, with the evidence score; what is missing and the single document that would close each gap (usually one key plan per floor zone); what was blocked. Keep forecasts and brokers' assumptions out of the model's facts.

## Things that go wrong

- A building name that also names a district or a neighbouring annex: filter by the registry's building/plot identifiers, not by name.
- Duplicate unit numbers across buildings on the same plot: key units by building id + unit number.
- Areas in mixed units (sq m and sq ft) inside one export: detect by magnitude and cross-check, flag what you converted.
- Merged units: the registry shows one large unit where older data shows two; show the discrepancy in the unit card.
- Marketing brochures of a neighbouring project with a similar name: read the title page before using anything from it.
