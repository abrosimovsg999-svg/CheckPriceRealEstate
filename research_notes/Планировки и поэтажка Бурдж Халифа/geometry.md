# Burj Khalifa — architectural / structural geometry for a dimensionally faithful 3D model

Companion machine-readable file: `geometry.json` (same folder). Raw OSM data: `osm_overpass_raw.json`, `osm_way_446646206_raw.json`.

Source abbreviations used below (all were actually opened and read, except where marked "snippet only"):

- **[Abd2010]** Abdelrazaq, "Design and Construction Planning of the Burj Khalifa", ASCE Structures Congress 2010 — https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf
- **[Abd2012]** Abdelrazaq, "Validating the Structural Behavior and Response of Burj Khalifa", IJHRB 2012 (CTBUH copy) — https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Structural-Behavior-and-Response-of-Burj-Khalifa.pdf
- **[Irwin-Baker]** Irwin (RWDI) & Baker (SOM), "The Wind Engineering of the Burj Dubai Tower" (c. 2006, design stage) — https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Wind_Engineering_of_the_Burj_Dubai_Tower.pdf
- **[Baker-Pawl2012]** Baker & Pawlikowski, "Higher and Higher: The Evolution of the Buttressed Core", Civil Engineering, Oct 2012 — https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BUTTRESSED_CORE-1.pdf
- **[NBM&CW]** "Burj Khalifa, World's Tallest Structure", NBM&CW Jan 2010 (secondary, compiles Baker et al.) — https://www.sefindia.org/?q=system%2Ffiles%2FBURJ+KHALIFA-World%27s+Tallest+Building.pdf
- **[CTBUH]** Skyscraper Center — https://www.skyscrapercenter.com/building/burj-khalifa/3
- **[ICC]** ICC Building Safety Journal — https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/
- **[ArchRecord-CE]** Architectural Record CE article "Beyond Limits" — https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1
- **[SkyMuseum]** Skyscraper Museum — https://skyscraper.org/?p=492
- **[Wiki]** https://en.wikipedia.org/wiki/Burj_Khalifa ; **[Wiki-ATT]** https://en.wikipedia.org/wiki/At_the_Top_(Burj_Khalifa)
- **[OSM]** https://www.openstreetmap.org/way/446646206 and Overpass query (building / building:part within 200 m of 25.19720, 55.27437, fetched 2026-11-29)

**Could not be accessed** (so nothing from them is used): the Baker/Korista/Novak CTBUH 2008 paper PDF (global.ctbuh.org → HTTP 404; web.archive.org blocked from this environment), burjkhalifa.ae pages and FACT-SHEET.pdf (HTTP 403), skyscrapercity.com thread with a tier-by-tier post (paywall redirect, HTTP 402), Scribd documents (JS wall), structuremag.org PDF (404), skyscraperpage.com diagrams (not attempted after the above), LEGO/paper-model instructions (not attempted).

---

## 1. Plan geometry: Y-shape, wings, core, module, orientation, entrances

### Takeaway
Published sources give the *rules* of the plan (three wings at 120°, hexagonal central core, four bays per wing at the base, strict 9 m module, ~9 m slab span, 600 mm corridor walls) but **no source found states wing length, wing width, core size, or corridor-wall spacing in metres**. Wing compass bearings are not published as numbers; from OSM geometry they derive to ≈66° (east), ≈186° (south), ≈306° (west/north-west), and engineering papers name the wings "south, west, east" and (design stage) "A, B, C".

### Cited Findings
- "The tower massing is organized around a central core with three wings. Each wing consists of four bays. At every seventh floor, one outer bay peels away as the structure spirals into the sky." — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf); identical text in [Abd2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Structural-Behavior-and-Response-of-Burj-Khalifa.pdf)
- "Its tripartite arrangement provides 120 degrees between wings" (said of the buttressed-core type, Tower Palace III/Burj Khalifa) — [Baker-Pawl2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BUTTRESSED_CORE-1.pdf)
- "Each of the three wings forming the Burj Khalifa's buttressed core is on a 9 m module"; design principles "included a rigorous 9 m module and a philosophy of no transfers" — [Baker-Pawl2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BUTTRESSED_CORE-1.pdf). Corroborated: "Designers adhered to a strict 9-meter (29.5 foot) module" — [ArchRecord-CE](https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1)
- Floor slabs: "200mm to 300mm two-way reinforced concrete flat plate slabs spanning approximately 9 meters between the exterior columns and the interior core wall"; at wing tips "225 mm to 250 mm two-way reinforced concrete flat slab system with 150 mm drop panels" — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf), [Abd2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Structural-Behavior-and-Response-of-Burj-Khalifa.pdf)
- Wall thicknesses: core walls "vary in thickness from 1300mm to 500mm"; link beams 800–1100 mm deep — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf). Centre core walls 500–600 mm, wing walls 600 mm, centre-corridor "spine web walls" 650 mm — [Abd2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Structural-Behavior-and-Response-of-Burj-Khalifa.pdf). "the perimeter column thickness of 600 mm (24 inches) matched the typical corridor wall thickness" — [ICC](https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/). "2-foot-thick corridor walls on either side of each wing act like the web of an I-beam" — [ArchRecord-CE](https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1)
- Structural anatomy of a wing: corridor (web) walls along the wing centre-line, terminating in "hammer head" walls, with "nose columns" at the wing tip; "the primary walls now lined the corridors at the center of each wing" (since 2003) — [Abd2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Structural-Behavior-and-Response-of-Burj-Khalifa.pdf), [Baker-Pawl2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BUTTRESSED_CORE-1.pdf)
- Core: "six-sided central core, or hexagonal hub" — [ICC](https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/). "Burj Khalifa's central core houses all vertical transportation with the exception of egress stairs within each of the wings"; "A typical floor contains three sets of concrete-encased fire stairs, one in each wing" — [Baker-Pawl2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BUTTRESSED_CORE-1.pdf), [ArchRecord-CE](https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1)
- Baker-Pawl2012 Figure 3B is a SOM framing plan (low-res raster in the PDF, 521×453 px): it shows the hexagonal core, 4 radial gridlines per wing (labelled S1…S4 on the south wing) and a north arrow, but the dimension strings and the level caption are **not legible** — [Baker-Pawl2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BUTTRESSED_CORE-1.pdf)
- Wing names in engineering literature: "Pumping line 1 situated at the center core, with pumping lines 2, 3 and 4 at the south, west, and east wings" — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf). Wind-tunnel naming: "Nose A, Nose B and Nose C" / "Tail A, Tail B, Tail C" — [Irwin-Baker](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Wind_Engineering_of_the_Burj_Dubai_Tower.pdf)
- Orientation rationale: less wind excitation for winds on a nose than on a tail; "This was born in mind when selecting the orientation of the tower relative to the most frequent strong wind directions for Dubai: northwest, south and east" — [Irwin-Baker](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Wind_Engineering_of_the_Burj_Dubai_Tower.pdf). "the tower was rotated 120 degrees from its original position so that the noses faced into the wind" — [ArchRecord-CE](https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1)
- OSM outline (way 446646206, v49, 49 nodes, ODbL): three lobes whose furthest vertices lie at 25.1963681/55.2740688 (south), 25.1975308/55.2749989 (east-north-east), 25.1977023/55.2734274 (north-west) — [OSM](https://www.openstreetmap.org/way/446646206). Full coordinate list in `geometry.json → osm_footprint`.
- Entrances (**search-snippet only, pages not opened**): "fully glazed entry pavilions … provide separate entries for the Corporate Suites at B1 and Concourse Levels, the Burj Khalifa residences at Ground Level, and the Armani Hotel at Podium Level" — [Alabbar Group](https://www.alabbargroup.com/?p=6282); Armani Hotel entrance is "between two lobe-like wings" — [Architectural Record](https://www.architecturalrecord.com/articles/7840-armani-hotel-dubai)

### Inferences (DERIVED — not published numbers)
- **Wing axis bearings (true north)**, computed from OSM building-part centroids relative to the OSM spire centroid (25.1972195, 55.2741554): **east wing ≈ 66°, south wing ≈ 186°, west wing ≈ 306°** (±2°; exactly 120° apart). This agrees with the published strong-wind directions the noses were aimed at (east, south, north-west).
- **Wing letters**: Irwin-Baker Fig. 2 draws wing A pointing page-up, B lower-right, C lower-left, with a NORTH arrow ≈40° clockwise of page-up → A ≈ 319°, B ≈ 79°, C ≈ 199°. Snapping to the OSM axes: **A = west/NW wing, B = east wing, C = south wing**. Low confidence (arrow read off a small figure; design-stage document).
- **Wing tip radius at ground/podium level** (centre → furthest OSM vertex): south 94.5 m, east 91.7 m, west 90.7 m. This is a mapper-traced outline (accuracy a few metres) and includes the low podium-level nose of each wing.
- **OSM footprint area** of the tower outline: ≈ 7,577 m² (shoelace). The frequently quoted "~8,000 m² footprint" was **not found** in any source opened here; the OSM-derived value is of the same order.
- 4 bays × 9 m module = 36 m of bay length per wing — valid only if one bay = one module, which no source states explicitly.

### Gaps
- No published metric values found for: wing length from centre, wing width, hexagonal core dimensions, spacing between the two corridor walls, podium/base diameter. These would have to be scaled from drawings (SOM plans in Baker-Pawl2012 Fig. 3 are too low-res).
- Which wing holds the hotel / residential / corporate entrance: not established. Only the levels of the three pavilions were found (snippet), not their compass positions.
- Which wing faces the Dubai Fountain / Dubai Mall / sea: not stated in any source read; derivable only by overlaying OSM surroundings (not done — the lake/fountain lies south-east of the tower per OSM neighbours "Lake Ride"/"Fountain Boardwalk" ticket kiosks at ≈25.1959, 55.2751, i.e. between the south and east wings; treat as indicative).

---

## 2. Setbacks: count, spiral direction, schedule

### Takeaway
The level-by-level setback schedule (which wing steps at which level) is **not published in any source that could be accessed**. What is published: one outer bay is removed "at every seventh floor" (nominal design concept), wings step in a **clockwise** sequence starting with wing A, and the total count is given as **27** (Wikipedia, others) or **26** (NBM&CW). `geometry.json → setback_schedule` is therefore an empty array.

### Cited Findings
- "The modular Y-shaped building, with a setback at every seventh floor, was part of the original design concept" — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf)
- "The three wings set back in a clockwise sequence with the A wing setting back first." — [Irwin-Baker](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Wind_Engineering_of_the_Burj_Dubai_Tower.pdf)
- "the setbacks in the three wings following a clockwise pattern (in contrast to the counterclockwise pattern in the original scheme)"; "the number and spacing of the setbacks changed, as did the shape of the wings" during wind-tunnel iterations — [Baker-Pawl2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BUTTRESSED_CORE-1.pdf)
- Conflict on direction: a web-search summary of Architectural Record describes the setbacks as a "counterclockwise spiral" (snippet only) — [Architectural Record](https://architecturalrecord.com/articles/11017-burj-khalifa). The two SOM/RWDI engineering papers (primary) both say clockwise.
- Count = 27: "there are 27 setbacks in a spiral pattern" — [Wiki](https://en.wikipedia.org/wiki/Burj_Khalifa)
- Count = 26: "one wing at each tier sets back in an upward spiraling pattern, decreasing the cross section of the tower … in twenty-six helical levels. There are 26 terraces." — [NBM&CW](https://www.sefindia.org/?q=system%2Ffiles%2FBURJ+KHALIFA-World%27s+Tallest+Building.pdf)
- Tier numbering exists in project documentation: Abdelrazaq's Fig. 2 labels "Tier 1, Tier 3, Tier 6, Tier 9" up the concrete tower, and the monitoring programme placed an accelerometer at "Tier23A" (above level 160M3, i.e. in the steel spire) and "twenty three (23) sonimometers at all terrace and setback levels including the top of the pinnacle" — [Abd2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Structural-Behavior-and-Response-of-Burj-Khalifa.pdf)
- "stainless steel fins, which maintain the tower's spiral geometry" continue on the spire — [SkyMuseum](https://skyscraper.org/?p=492)
- OSM contains a volunteer-modelled 3D massing of **27 stepped `building:part` ways** plus the pinnacle. Height tags (m), in ascending order with the wing/lobe each part belongs to (bearing derived): 35 (all three wings); 70 W, 105 E, 130 S; 160 W, 200 E, 235 S; 270 W, 315 E, 360 S; 405 W, 460 E, 520 S; then smaller parts on the inter-wing ("tail") axes 545 (≈6°), 560 (≈124°), 580 (≈246°); wing axes again 605 E, 625 S, 645 W; tails 660, 680, 700; 710 (central); 720, 740, 760; 828 (pinnacle) — [OSM Overpass data](https://www.openstreetmap.org/way/137140358) (all way IDs in `geometry.json → osm_building_parts`)

### Inferences (DERIVED)
- In the OSM massing the step order with height is W(306°) → E(66°) → S(186°) → W …, i.e. increasing compass bearing = **clockwise seen from above going upward**, and it starts with the west wing = wing A under the mapping derived in §1. This is consistent with Irwin-Baker ("clockwise, A first"), but OSM heights are rounded mapper estimates (multiples of 5 m), **not as-built data**.
- OSM radial step per wing setback: wing-part max radius 62.6 → 52.3 → 43.1 → 34.8 → 25.5 m (west wing), mean step ≈ 9.3 m — consistent with one 9 m module per setback (mapper may have drawn it that way deliberately).
- "Four bays per wing" × 3 wings = only 12 bay removals, fewer than 26/27 setbacks; the remaining setbacks must therefore occur in the nose/hammer-head zone and in the core above the wings (OSM shows the upper steps on the tail axes). No source read explains this explicitly.
- "Every seventh floor" × 26–27 setbacks ≈ 182–189 floors > 163, so the 7-floor interval cannot hold uniformly per setback for the whole tower; it is a nominal rule (possibly per wing, or original concept only). Do not generate a schedule from it without a drawing.

### Gaps
- Actual schedule {tier, level, wing}: not found. Most likely places: full Baker/Korista/Novak paper figures, SOM elevation drawings, skyscraperpage.com diagram, the SkyscraperCity post (https://www.skyscrapercity.com/threads/dubai-burj-khalifa-burj-dubai-worlds-tallest-structure-828m-2717ft-163-fl-com.534013/page-58, paywalled to bots) which reportedly lists tiers and wing letters ("Tier 10 begins with the wing A terrace" — snippet only).
- Number of bays removed per setback beyond "one outer bay": not otherwise specified.

---

## 3. Vertical dimensions: heights, level elevations, floor-to-floor

### Takeaway
Overall heights are well sourced (828 m architectural, 829.8 m tip, 584.5 m highest occupied floor, 555.7 m observatory). Only a handful of level elevations are published (L124 = 452 m, L148 = 555 m, L152–154 ≈ 585 m). **No source read gives typical floor-to-floor heights** for residential/hotel/corporate/mechanical floors, nor elevations of L43, L76, L123, L156 or L160.

### Cited Findings
- Architectural height 828 m; to tip 829.8 m; occupied height 584.5 m; observatory 555.7 m; 163 floors above ground, 1 below — [CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3)
- Wikipedia infobox: top floor 585.4 m; roof 739.4 m; floor count "154 + 9 maintenance"; antenna spire 242.5 m (article elsewhere says 242.6 m and 244 m) — [Wiki](https://en.wikipedia.org/wiki/Burj_Khalifa)
- "828 meters tall and compromise[d] of 162 floors above grade and 3 basement levels" — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf) (floor-count conflict: 162 vs 163 vs 154+9; basements 3 vs CTBUH 1 vs Wikipedia B1–B2)
- Level 124 observation deck at 452 m; Level 148 at 555 m; The Lounge (levels 152–154) at 585 m — [Wiki-ATT](https://en.wikipedia.org/wiki/At_the_Top_(Burj_Khalifa))
- Reinforced concrete "from the foundation level to level 156", then "structural steel braced frame from level 156 to the highest point"; spire bracing runs "from level 156 to the top of the spire at approximately 750 meter above the ground"; pinnacle top at 828 m — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf). Abd2012 also refers to "level 155 (top of concrete)" and "level 160M3" (mezzanine-style numbering of spire mechanical levels) — [Abd2012](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/Structural-Behavior-and-Response-of-Burj-Khalifa.pdf)
- Concrete pumped "to a then world record delivery height of 606 m", reaching "the 156th floor" — [Wiki](https://en.wikipedia.org/wiki/Burj_Khalifa); NBM&CW gives the pumping record as 601 m — [NBM&CW](https://www.sefindia.org/?q=system%2Ffiles%2FBURJ+KHALIFA-World%27s+Tallest+Building.pdf) (conflict 601 vs 606 m)
- "21st July 2007: Level 141 reached – becomes world's tallest building, surpassing Taipei 101, whose height is 509.2 m" — [NBM&CW](https://www.sefindia.org/?q=system%2Ffiles%2FBURJ+KHALIFA-World%27s+Tallest+Building.pdf) (i.e. L141 > ~509 m)
- Service elevator rise "504.2 meters" — [SkyMuseum](https://skyscraper.org/?p=492)
- Mechanical floors: "Seven two- to three-story-high mechanical floors are distributed throughout the building, about every 30 floors or so" — [ArchRecord-CE](https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1); "Seven double-storey height mechanical floors, distributed around every 30 storeys"; "three storey height outriggers" — [NBM&CW](https://www.sefindia.org/?q=system%2Ffiles%2FBURJ+KHALIFA-World%27s+Tallest+Building.pdf); "five sets of outriggers" — [ICC](https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/)
- Floor-use stack: hotel 1–8 and 38–39; Armani Residences 9–16; residential 19–37, 44–72, 77–108; corporate 112–121, 126–135, 139–147, 149–151; mechanical 17–18, 40–42, 73–75, 109–111, 136–138, 155, 160–163; sky lobbies 43, 76, 123; restaurant 122; communication 156–159 — [Wiki](https://en.wikipedia.org/wiki/Burj_Khalifa)

### Inferences (DERIVED)
- Mean floor-to-floor L124→L148 = (555 − 452)/24 = **4.29 m** (includes the 3 mechanical levels 136–138, so typical corporate floors are somewhat lower than this).
- Mean floor-to-floor ground→L124 = 452/124 = **3.65 m** (all uses mixed, including ~14 taller mechanical levels and tall hotel/lobby floors; assumes ground = level 0). Typical residential floors must therefore be below ~3.65 m, which is compatible with — but does not confirm — the commonly repeated ~3.2 m.
- L148 (555 m) → L152–154 (≈585 m): ~30 m over 4–6 levels, implying tall upper floors (≥5 m), consistent with mechanical level 155 just above.

### Gaps
- Floor-to-floor heights by use (residential ~3.2 m, corporate ~4 m etc.): **no source found**; the figures in the brief remain unverified.
- Elevations of L43, L76, L123, L156 (the "585.7 m top of concrete" figure was not found in any source read), L160, and the mechanical floors: not found.

---

## 4. Floor areas and floor plates

### Takeaway
Tower GFA is 309,473 m² (CTBUH); engineering papers quote 280,000 m² for the tower and 460,000–465,000 m² for tower + podium/project. Per-level floor-plate areas are not published; the only plate figure found is "as low as 5,000 sq ft" at the top.

### Cited Findings
- Tower GFA 309,473 m² / 3,331,140 ft² — [CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3); same figure — [SkyMuseum](https://skyscraper.org/?p=492)
- "The tower has 280,000 m2 of area"; "Total area: Tower + Podium: 465,000 sq. m" — [NBM&CW](https://www.sefindia.org/?q=system%2Ffiles%2FBURJ+KHALIFA-World%27s+Tallest+Building.pdf); "The 280,000-square-meter (3,000,000-square-foot) multi-use Burj Khalifa Tower" — [ICC](https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/)
- "multi-use development tower with a total floor area of 460,000 square meters"; site area "approximately 105,600m2 … encompassing the tower, the office annex, the pool annex, and the parking areas" — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf)
- Upper floors "with floor areas as low as 5,000 square feet" — [ArchRecord-CE](https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1)
- Setbacks create "27 different floor plate sizes" (search-summary wording, source page not opened) — [Architizer](https://architizer.com/projects/burj-khalifa)

### Inferences (DERIVED)
- 309,473 m² / 163 floors ≈ 1,900 m² mean gross plate (crude; includes mechanical floors).
- OSM-derived tower outline area ≈ 7,577 m² at ground (§1).

### Gaps
- Typical gross floor-plate area at base / mid / upper levels: not found. "~8,000 m² footprint": not found in sources read.

---

## 5. Podium, spire / pinnacle, structure above L156

### Takeaway
Pinnacle pipe geometry is well documented: steel pipe tapering from 2,100 mm dia × 60 mm wall at its base to 1,200 mm × 30 mm at the top (828 m), ~350 t; braced steel spire structure from L156 to ≈750 m. Podium dimensions are not published in sources read.

### Cited Findings
- "The pinnacle consists of structural steel pipe section varying from 2100mm diameter x 60mm thick at the base to 1200mm diameter x 30mm thick at the top (828m)." — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf)
- "At Level 156, the reinforced concrete core wall will reach its highest point and serves as the foundation for the spire's structural steel works"; spire steel surrounds "the central spine pinnacle structure"; pinnacle sections "stacked from level 156 and lifted to the final position from within the spire"; lift "in three steps" — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf) (SkyMuseum says "eight separate lift cycles" with "three hydraulic strand jacks" — [SkyMuseum](https://skyscraper.org/?p=492))
- "The central pinnacle pipe weighs 350 tonnes and has a height of 200 m" — [Wiki](https://en.wikipedia.org/wiki/Burj_Khalifa); versus "The final 136 meters of the spire, a steel pipe weighing 350 tons … over twenty sections welded together to form a hollow steel structure over 110 meters long" — [SkyMuseum](https://skyscraper.org/?p=492) (conflict: 200 m vs 136 m vs >110 m)
- Spire "jacked to its full height of over 200 meters (700 feet)" — [ICC](https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/)
- Project composition: "160+ storey tower, adjacent podium structure, separate six storey office annex, two-storey pool annex" — [NBM&CW](https://www.sefindia.org/?q=system%2Ffiles%2FBURJ+KHALIFA-World%27s+Tallest+Building.pdf)
- Foundation: 3.7 m thick raft poured in four pours (three wings + centre core) — [ICC](https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/); 1,500 mm dia bored piles ≈45 m below raft — [Abd2010](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf); 192 piles, 43 m — [Wiki](https://en.wikipedia.org/wiki/Burj_Khalifa) (194 piles per [ArchRecord-CE](https://continuingeducation.bnpmedia.com/architect/courses/areditorial/beyond-limits/1))

### Inferences (DERIVED)
- 828 − 584.5 = 243.5 m of structure above the highest occupied floor; pinnacle pipe visible above the braced spire ≈ 828 − 750 ≈ 78 m (if "approximately 750 m" is the top of the bracing).

### Gaps
- Podium plan dimensions / base diameter; plan sizes of the steel tiers above L156; exact elevation where the pipe emerges: not found.

---

## 6. Freely licensed existing geometry

### Takeaway
OpenStreetMap has both the tower outline and a 27-step Simple-3D-Buildings massing (ODbL) — raw data saved alongside these notes. Open 3D models exist under CC-BY on Sketchfab and BlendSwap but their dimensional accuracy is unverified; Wikimedia Commons has only silhouette SVGs (CC BY-SA), no CAD plans.

### Cited Findings
- OSM building outline: **way 446646206**, tags `building=yes`, `building:levels=163`, `maxheight=828`, `roof:shape=flat`, `wikidata=Q12495`, `old_name=Burj Dubai`, `start_date=2010-01-04`; 49 nodes; licence ODbL 1.0 — [OSM](https://www.openstreetmap.org/way/446646206). Nominatim returns this way for "Burj Khalifa" (bbox 25.1963681–25.1977023, 55.2734274–55.2749989) — [Nominatim](https://nominatim.openstreetmap.org/search?q=Burj+Khalifa&format=json)
- OSM `building:part` ways (heights in tag `height`): base parts with `height=15`, `building:levels=25` (sic): 137153127, 1094648913–1094648917; wing steps 137140331/334/336 (35 m), 137140358 (70), 137140345 (105), 137140366 (130), 137140340 (160), 137140354 (200), 137140355 (235), 137140374 (270), 137140371 (315), 137140368 (360), 137140348 (405), 137140363 (460), 137140361 (520); upper core 137153139 (545), 137153141 (560), 137153140 (580), 137153138 (605), 137153137 (625), 137153135 (645), 617912395 (660), 137153136 (680), 137153131 (700), 137147712 (710), 137153143 (720), 137153142 (740), 137153144 (760); pinnacle 137147715 (828, `building:material=metal`) — [OSM example part](https://www.openstreetmap.org/way/137147715). No building relation for the tower was returned (only relation 18195959 = Dubai Mall). Downloadable without login via the OSM API / Overpass.
- Sketchfab "Burj Khalifa" by noears6: CC BY 4.0, 16.7k triangles / 7k vertices, published 2018-11-25, "Download 3D Model" button — [Sketchfab](https://sketchfab.com/3d-models/burj-khalifa-59e6dd74e5f647158de568b5a7f9cab7). (Sketchfab downloads generally need a free account; formats not listed on the page; the description wrongly says "roof height of 828 m".)
- BlendSwap "Khalifa tower (Burj Khalifa)" listed as CC-BY, .blend (search snippet only, page not opened; BlendSwap requires an account) — [BlendSwap](https://blendswap.com/blend/25515)
- Wikimedia Commons SVGs (silhouette elevations in height-comparison charts, not dimensioned drawings): File:Burj Khalifa Height.svg (CC BY-SA 3.0, Astronaut/Mess) — [Commons](https://commons.wikimedia.org/wiki/File:Burj_Khalifa_Height.svg), direct https://upload.wikimedia.org/wikipedia/commons/8/87/Burj_Khalifa_Height.svg ; File:BurjKhalifaHeight.svg (CC BY-SA 3.0) — [Commons](https://commons.wikimedia.org/wiki/File:BurjKhalifaHeight.svg); File:BurjDubaiHeight.svg (CC BY-SA 2.0 fr, Rama) — [Commons](https://commons.wikimedia.org/wiki/File:BurjDubaiHeight.svg). Other hits: File:Бурдж-Халифа.svg, File:Burdż Chalifa.svg (licences not checked).
- CGTrader / TurboSquid models are paid, royalty-free licences (not open) — [CGTrader example](https://www.cgtrader.com/3d-models/exterior/skyscraper/burj-khalifa-3d-model)

### Inferences
- The OSM 3D parts are the only freely licensed, login-free geometry that already encodes a 27-step clockwise massing in real-world coordinates; suitable as a scaffold, but heights (5 m-rounded) and the base parts' `height=15`/`levels=25` tags are plainly approximate/inconsistent and must be re-anchored to the sourced elevations in §3.
- The Commons silhouette SVGs could be used to scale setback elevations graphically (derived, not authoritative).

### Gaps
- Thingiverse / Printables / GrabCAD / 3D Warehouse: no specific open-licensed model was verified (search returned none). LEGO Architecture 21031/21055 and paper-model drawings: not checked.
- Geometric accuracy of the Sketchfab and BlendSwap models was not inspected.
