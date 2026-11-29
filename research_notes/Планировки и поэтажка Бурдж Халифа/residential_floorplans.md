# Burj Khalifa residential floor plans, unit numbering and per-floor layout (floors 19–37, 44–72, 77–108)

Research date: 29 Nov 2026. Companion files in this folder: `floorplan_sources.json` (23 sources), `unit_types.json` (76 size/type records), `units_verified.json` (31 unit records), `floor_plates.json` (7 floor bands).

Downloads are in `/tmp/claude-0/-home-user-CheckPriceRealEstate/86475c8c-c003-5136-886d-0e880c3dc9f2/scratchpad/floorplans/` (session scratchpad — it can be cleared, so copy anything worth keeping). All of it is third-party data and was only read, never executed.

Naming trap that affects every search: **"The Residence | Burj Khalifa" is today a separate Emaar building next to the tower** (33–35 apartments of 4,000–15,900 sq ft, three per floor). Most "The Residence Burj Khalifa floor plans" pages (Binayah, Tanami, Metropolitan, OPR, psinv, Property Finder new-projects, the 8-image gallery on dxboffplan) show that project, not the apartments inside the tower — [Emaar](https://www.emaar.com/en/properties/the-residence-burj-khalifa); [Metropolitan](https://metropolitan.realestate/burj-khalifa-district/the-residence-burj-khalifa/). Emaar's own 2021 documents call the in-tower apartments "Burj Khalifa Residences" — [Emaar floor-plan PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf).

## Unit numbering scheme, units per floor, and how positions map to wings and views

### Takeaway
The unit number is floor + two-digit position (2301 = floor 23, position 01; 10405 = floor 104, position 05), confirmed by developer drawings and DLD-registered sales, but **no whole-floor plate with unit numbers was found for any floor from 19 to 108**, so the position → wing → view mapping cannot be drawn from public sources. Only fragments are supported: one unnamed mid-zone floor has 10 apartments, floor 104 has at least 5, floor 21 has positions up to at least 17, and the xx02 stack on floors 78–91 is a 2BR+maid of 2,036 sq ft marketed with fountain view.

### Cited Findings
**Number format**
- DLD-registered resales list `property_number` next to `floor`: 2301 → floor 23, 2106 → 21, 3609 → 36, 6210 → 62, 6106 → 61, 8801/8802 → 88, 2117 → 21, 1413 → 14 — [dxboffplan (DLD data)](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/)
- Emaar's unit sheets print a location code in the form "Burj Khalifa Zone 4-104-10401", i.e. zone – floor – floor+position — [Emaar floor-plan PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- **Two numbering systems exist for the same apartment.** The same sheets print a different "UNIT NO.": 9122 = loc code 9102; 9126 = 9106; 10422–10426 = 10401–10405; 10523–10525 = 10502–10504 — [Emaar floor-plan PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- The DLD record for 8802 is 189.15 sq m, identical to Emaar's sheet for "unit 9122 / loc code 9102" (189.15 sq m), so the DLD/broker number follows the loc-code pattern (floor + position 02), not the Emaar sales "UNIT NO." — [dxboffplan](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/); [Emaar PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- Broker listings use the same floor+position numbers: 2010, 2704, 2903, 4302, 5103, 5606, 7802, 7803, 8202, 8203, 10103 — [VVS Estate](https://vvsestate.com/?s=burj+khalifa)

**Zones**
- Floors 91, 104 and 105 are "Zone 4" in Emaar's location codes — [Emaar PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- Portals list sub-locations "Burj Khalifa Zone 2", "Zone 2B" and "Zone 3" — [Property Finder Zone 3](https://www.propertyfinder.ae/en/area-insights/dubai/downtown-dubai-burj-khalifa-area-burj-khalifa-zone-3); [VVS Estate Zone 2 listing](https://vvsestate.com/property/burj-khalifa-zone-2/)

**Units per floor**
- Armani Residences, levels 9–16 (below the requested range): the key plan on each suite sheet shows **18 suites, numbered 01–18** — [Caspian Properties](https://caspian-properties.com/floor-plan/burj-khalifa-floor-plans/). This matches 144 Armani residences on 8 floors — [mrburjkhalifa.com](https://mrburjkhalifa.com/burj-khalifa/)
- A whole residential floor owned by Abdulla Al Rostamani Properties "comprises 10 exclusive apartments": 1BR 1,096 sq ft, 2BR 1,716–2,056 sq ft, 3BR 2,663 sq ft. The floor number is not given — [AARP](https://aarp.ae/properties/burj-khalifa/)
- Floor 104 has at least five apartments (loc codes 10401–10405); floor 105 shows 10502–10504 — [Emaar PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- Floor 21 has a unit 2117, so position numbers there run to at least 17 — [dxboffplan](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/)
- Floors 107–108: one duplex ("Sky Palace"), about 21,000 sq ft, sold as shell with a private lift — [Propsearch](https://propsearch.ae/dubai/burj-khalifa). Some press says it occupies "the entire 108th floor" rather than 107–108 — [Khaleej Times](https://www.khaleejtimes.com/lifestyle/inside-burj-khalifa-penthouse)

**Numbering direction (only evidenced on Armani floors 9–16)**
- Read from the key plan (local file `derived/armani_keyplan_suite17_x4.png`): 01 sits beside the core on one wing, numbers run out to the wing tip (04), back along the other face (05, 06), continue around the second wing (07–11, tip 09) and finish on the third wing (12–18, tip shared by 14 and 15). The sheet's north arrow points to the upper right of the drawing — [Caspian Properties](https://caspian-properties.com/floor-plan/burj-khalifa-floor-plans/)

**Position → type → view evidence (floors 19–108)**

| Position | Floors where seen | Type and area | View as stated by broker | Source |
|---|---|---|---|---|
| 02 | 78, 82, 88, 91 | 2BR + maid, 2,036 sq ft (189.15 sq m) | Fountain (7802, 8202) | [VVS 7802](https://vvsestate.com/property/burj-khalifa-tower-6/), [VVS 8202](https://vvsestate.com/property/burj-khalifa-tower-7/), [dxboffplan 8802](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/), [Emaar 9102](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf) |
| 03 | 78, 82 | Not stated; sold as a pair with xx02 | — | VVS (same pages) |
| 01 | 88 | 1BR, 1,133 sq ft (105.26 sq m) | — | dxboffplan |
| 06 | 91 | 2BR, 2,033 sq ft, no maid room | — | Emaar PDF |
| 01, 02, 05 | 104 (02 also 105) | 2BR, 2,108 sq ft | — | Emaar PDF |
| 03 | 104, 105 | 2BR + maid, 2,358 sq ft | — | Emaar PDF |
| 04 | 104, 105 | 2BR, 2,218 sq ft | — | Emaar PDF |
| 03 | 101 | 4BR + maid + study, 4,493 sq ft | Full fountain and full sea | [VVS 10103](https://vvsestate.com/property/burj-khalifa-tower-9/) |
| 06 | 56, 61 | 1BR, 1,096 sq ft (101.82 sq m) | Fountain (5606) | [VVS 5606](https://vvsestate.com/property/burj-khalifa/), dxboffplan 6106 |
| 10 | 62 | 3BR, 2,663 sq ft (247.40 sq m) | — | dxboffplan |
| 03 | 51 | 2BR, 1,778 sq ft | Partial fountain | [VVS 5103](https://vvsestate.com/property/burj-khalifa-tower-5/) |
| 02 | 43 (as printed) | 2BR, 1,778 sq ft | Fountain | [VVS 4302](https://vvsestate.com/property/burj-khalifa-tower-4/) |
| 09 | 36 | 2BR, 1,639 sq ft (152.27 sq m) | — | dxboffplan |
| 03 | 29 | 3BR + maid, 2,333 sq ft | DIFC and sea | [VVS 2903](https://vvsestate.com/property/burj-khalifa-tower-8/) |
| 04 | 27 | 2BR + study, 1,639 sq ft | DIFC | [VVS 2704](https://vvsestate.com/property/burj-khalifa-tower-3/) |
| 01 | 23 | 1BR, 1,103 sq ft (102.47 sq m) | — | dxboffplan |
| 06, 17 | 21 | 1BR 1,103 sq ft (06); 1BR 936 sq ft (17) | — | dxboffplan |
| 10 | 20 | 1BR, 986 sq ft | Sea | [VVS 2010](https://vvsestate.com/property/burj-khalifa-2-2/) |

- The SOM "typical floor plan" published by Domus shows only the Y-shaped structure and core, with no unit divisions or numbers — [Domus](https://www.domusweb.it/en/buildings/burj-khalifa.html)
- The data site that analyses DLD sales says facing and view per layout are "being confirmed" and that it does "not guess, because two apartments of the same size can face different ways" — [mrburjkhalifa.com](https://mrburjkhalifa.com/apartments/2-bedroom/1778-sq-ft/)

### Inferences
- The floor+position number is the one a broker model should key on; the Emaar sales "UNIT NO." (9122, 10422…) is a second label seen only in the 2021 Emaar sheets and should be stored as an alias.
- A suffix does not hold one type through a whole zone: 1,639 sq ft is xx04 on floor 27 but xx09 on floor 36, and 1,778 sq ft is xx02 on 43 and xx03 on 51. This is consistent with the plate losing bays at each setback, so stacks should be modelled per setback tier, not per zone.
- The AARP floor is almost certainly in the 44–72 band: its sizes (1,096, 1,716, 2,056, 2,663) all trade on roughly floors 47–69 in DLD data. That gives 10 apartments per floor for at least part of that band, and unit 6210 fits a 10-unit floor.
- Unit count falls with height: 18 per floor on 9–16, at least 17 positions on 21, 10 on a mid-zone floor, at least 5 on 104.
- Mapping "Zone 2 = 19–37, Zone 3 = 44–72, Zone 4 = 77–108" is likely (Zone 4 is confirmed for 91–105) but no primary source states the other two.

### Gaps
- **No whole-floor plate with unit positions for any floor 19–108.** No stacking plan, unit matrix or availability chart was found in English, Russian or Arabic searches.
- Wing and compass orientation per position: not available. The Emaar unit sheets have no key plan or north arrow. Views above come only from broker wording for single units.
- Exact units per floor for 19–37, 77–103 and 105–106 are unknown.
- Unit 4302 conflicts with the usual description of level 43 as a sky lobby; the number is reported as printed and should be checked.
- dxboffplan holds 374 DLD transactions with unit numbers, but only the latest 10 are in the public page; the rest come from the site's API, which this session was not permitted to query. That table is the single best route to a fuller unit list.
- web.archive.org is blocked in this environment, so no archived 2004–2009 "Burj Dubai" sales brochures could be checked. Those brochures, which carried key plans like the Armani sheets, are the most likely place for the missing floor plates.

## Unit types and areas

### Takeaway
A consistent catalogue of about 60 layouts exists: Bayut lists 63 plans with type labels and areas, and nearly all those areas match exact sizes in DLD sales data, which also gives the floor band where each size trades. The type letters are portal labels rather than confirmed Emaar codes, and no source publishes a breakdown of the "900 residences" by type.

### Cited Findings
**Totals**
- The official fact sheet wording is "900 residences including studios and one, two, three and four-bedroom apartments" (read from a search snippet; the PDF returned HTTP 403) — [burjkhalifa.ae fact sheet](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf)
- The DLD project record (no. 1462, "Burj Khalifa Towers") shows 1,078 total units, which would include the 144 Armani Residences and the corporate suites — [dxboffplan (DLD record)](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/)
- DLD sales since 2009 by bedroom: 61 studio, 726 one-bed, 1,120 two-bed, 219 three-bed, 55 four-bed, 2 five-bed (sales, not unit counts) — [mrburjkhalifa.com](https://mrburjkhalifa.com/apartments/)

**Size ranges that occur in DLD sales (sizes with 10 or more sales)**
- Studio: 546 sq ft (548 sq ft also occurs, 9 sales) — [mrburjkhalifa studio](https://mrburjkhalifa.com/apartments/studio/)
- 1BR in floors 19–108: 826, 936, 968, 986, 1,096, 1,098, 1,103, 1,133, 1,173, 1,378 sq ft. Sizes of 1,011–1,185 sq ft trade on floors 9–16 and are Armani Residences — [mrburjkhalifa 1-bedroom](https://mrburjkhalifa.com/apartments/1-bedroom/)
- 2BR: 1,428 to 2,388 sq ft in 23 sizes — [mrburjkhalifa 2-bedroom](https://mrburjkhalifa.com/apartments/2-bedroom/)
- 3BR: 2,323, 2,333, 2,663, 2,728, 2,923 sq ft — [mrburjkhalifa 3-bedroom](https://mrburjkhalifa.com/apartments/3-bedroom/)
- 4BR: 4,279, 4,493, 4,596, 6,141, 6,306, 6,406, 6,457, 7,161, 10,042 sq ft — [mrburjkhalifa 4-bedroom](https://mrburjkhalifa.com/apartments/4-bedroom/)
- 5BR: one size, 20,979 sq ft, 2 sales (2022 and Nov 2025) — [mrburjkhalifa 5-bedroom](https://mrburjkhalifa.com/apartments/5-bedroom/)
- DLD does not label any unit "penthouse"; portal listings used the word for 7,161 and 3,941 sq ft units — [mrburjkhalifa penthouses](https://mrburjkhalifa.com/apartments/penthouses/)

**Layout catalogue: Bayut label and area — [Bayut](https://www.bayut.com/floorplans/dubai/downtown-dubai/burj-khalifa-area/burj-khalifa/); floor band and sales count — [mrburjkhalifa.com](https://mrburjkhalifa.com/apartments/)**

Floor band = 10th–90th percentile of DLD sales with a known floor; the site marks these "being confirmed". "—" means the size has fewer than 10 DLD sales or no floor data.

| Beds | Bayut type | sq ft | Floor band | DLD sales | Positions seen |
|---|---|---|---|---|---|
| Studio | A | 548 | — | 9 | |
| Studio | B | 546 | 20–25 | 51 | |
| 1 | B | 826 | 20–29 | 47 | |
| 1 | C | 936 | 21–27 | 46 | 17 (fl. 21) |
| 1 | — (not on Bayut) | 968 | 48–51 | 24 | |
| 1 | — (not on Bayut) | 986 | 13–32 | 69 | 10 (fl. 20) |
| 1 | C | 988 | — | — | |
| 1 | D and J | 1,096 | 48–63 | 104 | 06 (fl. 56, 61) |
| 1 | E | 1,098 | 21–32 | 31 | |
| 1 | D | 1,103 | 21–30 | 107 | 01 (fl. 23), 06 (fl. 21) |
| 1 | F | 1,133 | 79–90 | 71 | 01 (fl. 88) |
| 1 | G / I | 1,138 / 1,148 | — | — | |
| 1 | B | 1,173 | 46–52 | 22 | |
| 1 | A | 1,253 | — | — | |
| 1 | E | 1,378 | 49–60 | 48 | |
| 1 | H / R | 1,388 / 1,406 | — | — | |
| 2 | A | 1,428 | 44–59 | 51 | |
| 2 | A | 1,546 | 20–32 | 102 | |
| 2 | Q / U | 1,578 / 1,613 | — | — | |
| 2 | B | 1,639 | 27–36 | 122 | 04 (fl. 27), 09 (fl. 36) |
| 2 | C | 1,663 | — | — | |
| 2 | E | 1,716 | 47–64 | 69 | |
| 2 | F | 1,778 | 45–59 | 123 | 02 (fl. 43), 03 (fl. 51) |
| 2 | M | 1,868 | — | 15 | |
| 2 | D | 1,888 | 48–67 | 106 | |
| 2 | N | 1,909 | 68–84 | 30 | |
| 2 | O | 1,926 | 10–67 (median 14) | 60 | |
| 2 | K | 1,968 | 79–82 | 21 | |
| 2 | C | 2,008 | 27–36 | 65 | |
| 2 | L | 2,033 | 88–96 | 19 | 06 (fl. 91) |
| 2 | I | 2,036 | 77–96 | 46 | 02 (fl. 78, 82, 88, 91) |
| 2 | B | 2,038 | 65–70 | 22 | |
| 2 | H | 2,053 | 48–69 | 62 | |
| 2 | G | 2,056 | 48–69 | 64 | |
| 2 | — (not on Bayut) | 2,058 | 13–85 (median 82) | 31 | |
| 2 | 44TI (and "FLIP") | 2,108 | 104–106 | 22 | 01, 02, 05 (fl. 104–105) |
| 2 | J | 2,109 | — | — | |
| 2 | P | 2,203 | 78–86 | 19 | |
| 2 | 43SI | 2,218 | — | — | 04 (fl. 104–105) |
| 2 | 47WI | 2,298 | 105–107 | 13 | |
| 2 | 42RI | 2,358 | — | — | 03 (fl. 104–105) |
| 2 | J2 | 2,388 | 81–85 | 11 | |
| 3 | B (two entries) | 2,323 | 43–51 | 29 | |
| 3 | A | 2,333 | 22–37 | 74 | 03 (fl. 29) |
| 3 | C and D | 2,663 | 56–90 (median 65) | 67 | 10 (fl. 62) |
| 3 | G | 2,728 | 80–94 | 31 | |
| 3 | H | 2,923 | 90–95 | 17 | |
| 4 | D / B / A / C | 3,963 / 4,128 / 4,228 / 4,279 | — | 4,279: 8 | |
| 4 | F | 4,493 | 101–105 | 13 | 03 (fl. 101) |
| 4 | E | 4,596 | — | 12 | |
| 4 | A and B | 4,983 | — | — | |

- Emaar's own drawings confirm three of these exactly: 2,108 sq ft (195.84 sq m), 2,218 sq ft (206.06 sq m) and 2,358 sq ft with maid's room (219.07 sq m) on levels 104–105, plus 2,036 sq ft with maid's room and 2,033 sq ft on level 91 — [Emaar PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- A listing for a 2,358 sq ft 2BR is titled "Highest residential unit in the world" — [Bayut listing](https://www.bayut.com/property/details-7347541.html)
- A 3BR + maid of 2,333 sq ft is advertised as "Type A", matching the Bayut label — [Bayut listing](https://www.bayut.com/property/details-4997600.html)
- "Agents also give their own type letters to layouts, which are not Emaar codes" — [mrburjkhalifa penthouses](https://mrburjkhalifa.com/apartments/penthouses/)
- fäm Properties lists 62 plans (2 studio, 17 one-bed, 29 two-bed, 6 three-bed, 8 four-bed), 546–4,983 sq ft — search snippet only, the page returned HTTP 503 — [fäm Properties](https://famproperties.com/downtown-dubai/burj-khalifa-area/floorplans)

### Inferences
- The request's working assumptions hold with adjustments: studios are 546–548 sq ft (not up to 600); 1BR in floors 19–108 run 826–1,406 sq ft; 2BR 1,428–2,388; 3BR 2,323–2,923; 4BR start at about 3,963 sq ft.
- Layouts are zoned by height: studios and the small 1BR (826–1,103) only in about 20–32; 1,096/1,716/1,778/1,888/2,053/2,056 in about 45–69; 1,133, 1,968, 2,033, 2,036, 2,203, 2,728, 2,923 in about 77–96; 2,108–2,358 2BR and 4,493 4BR above 100.
- The 4-code labels 42RI, 43SI, 44TI, 47WI look like original drawing codes rather than portal letters, since their areas match the Emaar 104–105 sheets exactly, but nothing confirms this.
- Sizes on Bayut with no DLD match at 10+ sales (988, 1,138, 1,148, 1,253, 1,388, 1,406, 1,578, 1,613, 1,663, 2,109, most 4BR) are either rare layouts or portal errors. They are marked medium confidence in `unit_types.json`.
- 1,926 sq ft and 2,058 sq ft have floor bands spanning Armani floors and upper floors, so each size probably covers two different layouts.

### Gaps
- No published breakdown of the 900 residences by type or by zone.
- No official Emaar type-code list; the only developer codes found are the location codes.
- Where Bayut gives two types for one area (D and J at 1,096; C and D at 2,663; A and B at 4,983), public data cannot tell which unit is which.
- Floor bands are statistical (middle 80% of a sample of 562 units), not the full set of floors where a layout exists.
- No floor plan of the 107–108 duplex was found.

## Sources with actual floor plan images or PDFs

### Takeaway
Three sources carry real drawings: Emaar's 2021 PDF (10 unit plans, levels 91/104/105, with unit numbers), Bayut (63 furnished 3D renders, no unit numbers) and Caspian Properties (18 original Armani Residences sheets for levels 9–16, the only ones with a whole-floor key plan). Most other named portals either blocked access or show the wrong project.

### Cited Findings
| Source | What it contains | Format | Got it? | Local copy (under the scratchpad `floorplans/` folder) |
|---|---|---|---|---|
| [Emaar "Burj Khalifa Residences – Floor Plans"](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf), also at [dxboffplan storage](https://storage.dxboffplan.com/files/2021/01/Burj-Khalifa-Residence-floor-Plan.pdf) | 10 dimensioned 2D plans, 2BR and 2BR+maid, each with UNIT NO., LOC. CODE, area, room areas. No key plan | PDF, 11 pages, created 27 Jun 2021 | Yes, all pages read | `mitchells/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf`, `dxboffplan/Burj-Khalifa-Residence-floor-Plan.pdf` (same document) |
| [Emaar apartments brochure](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_APARTMENTS_BROCHURE.pdf) | Marketing text; amenities on levels 43, 76, 77; penthouse over two floors. No plans | PDF, 15 pages | Yes (text read) | `mitchells/BURJ_KHALIFA_APARTMENTS_BROCHURE.pdf` |
| [Bayut floor plans](https://www.bayut.com/floorplans/dubai/downtown-dubai/burj-khalifa-area/burj-khalifa/) | 63 entries, studio to 4BR, type label + area; detail pages `…/floorplans/details-NNNNN.html` | JPEG 3D renders, 800×600, at `https://images.bayut.com/thumbnails/{id}-800x600.jpeg` | Yes, all 63 downloaded; 4 viewed | `bayut/` (63 files, named by beds, type, area, page id) |
| [Caspian Properties](https://caspian-properties.com/floor-plan/burj-khalifa-floor-plans/) | "Burj Dubai – typical floor levels 9 to 16": Armani suites 01–18 with areas and key plan | 18 JPEG | Yes; key plan and area labels read | `caspian/`; enlarged key plan in `derived/armani_keyplan_suite17_x4.png` |
| [Domus / SOM](https://www.domusweb.it/en/buildings/burj-khalifa.html) | Typical structural floor plan, no units | JPEG | Yes, viewed | `domus/domus-22.jpg` |
| [dxboffplan](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/) | DLD transactions with unit numbers; re-hosted Emaar PDFs | HTML, PDF | Partly (10 of 374 transactions) | `dxboffplan/` |
| [mrburjkhalifa.com](https://mrburjkhalifa.com/apartments/) | 49 layout pages: size, sales, floor band. No drawings | HTML | Yes, all 49 | `../html/mrbk/` |
| [fäm Properties](https://famproperties.com/downtown-dubai/burj-khalifa-area/floorplans) | 62 floor plans per snippet | — | No, HTTP 503 | — |
| [Binayah](https://www.binayah.com/dubai/floor-plans/downtown-dubai/burj-khalifa/) | Type table per snippet; rendered client-side | — | No | — |
| [Property Finder](https://www.propertyfinder.ae/en/area-insights/dubai/downtown-dubai-burj-khalifa-area-burj-khalifa) | Listings; floor-plan section not reached | — | No (empty HTTP 202 to curl) | — |
| Tanami, Luxhabitat, FazWaz, Betterhomes, YallaValue | — | — | No (403 / 429 / Cloudflare) | — |
| [Square Yards](https://www.squareyards.ae/new-projects/property-in-dubai/burj-khalifa-148137/floor-plans) | Site under maintenance | — | No | — |
| [SlideShare brochure upload](https://www.slideshare.net/slideshow/burj-khalifa-residence-in-dubai-uae-brochurepdf/252084180) | "Burj Khalifa Residence in Dubai UAE Brochure.pdf"; likely the 2021 brochure | — | No (script stub) | — |

- What was read from the Emaar sheets: every plan shows the curved glazed perimeter, a round structural column inside the living/dining area, and entry from the corridor side; 10401/10405 and 10402 are mirror images; 9102 and 10403 include a maid's room with bath — [Emaar PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- Armani suite areas read from the sheets: 01 and 18 = 1,068 sq ft; 02 and 17 = 1,088; 03, 10, 16 = 1,263; 05 and 13 = 1,254; 04 and 09 (wing tips) = 2,237; 06, 12, 14 = 2,019; 11 = 2,168; 15 = 1,095. Sheets for 07 and 08 are missing because the files with those names show Suites 03 and 10 — [Caspian Properties](https://caspian-properties.com/floor-plan/burj-khalifa-floor-plans/)

### Inferences
- The Armani sheets prove that the original Emaar/"Burj Dubai" unit sheets carried a key plan with position numbers. Equivalent sheets for floors 19–108 therefore exist in the original sales packs and SPAs; they are simply not on the open web. Owners' SPA annexes are the practical source for the broker.
- Bayut's renders are redrawn artwork: good for room arrangement, unusable for locating a unit on the floor.

### Gaps
- Scribd, Issuu, Pinterest, Telegram and Russian-language sites: searches returned no in-tower floor plates; Russian results pointed to Binayah's Russian page for the separate "The Residence" project.
- Property Finder, fäm, Binayah, Tanami, Luxhabitat, Betterhomes, Houza, Haus & Haus, Allsopp & Allsopp, Engel & Völkers and Driven were either blocked or yielded no plan files in this session; they were not all individually confirmed empty.

## Individually verified units

### Takeaway
31 records covering 30 distinct apartments are in `units_verified.json`: 10 from Emaar drawings (high confidence), 9 from DLD transactions (medium; one of them, 1413, is on an Armani floor), 9 with views from one broker's listings (medium), two unit numbers with no details, and one corroborating record for 8202. Views exist only for the broker-listed units.

### Cited Findings
- Emaar drawings — loc code (Emaar sales unit no.): 9102 (9122) 2BR+maid 2,036; 9106 (9126) 2BR 2,033; 10401 (10422) 2BR 2,108; 10402 (10423) 2BR 2,108; 10403 (10424) 2BR+maid 2,358; 10404 (10425) 2BR 2,218; 10405 (10426) 2BR 2,108; 10502 (10523) 2BR 2,108; 10503 (10524) 2BR+maid 2,358; 10504 (10525) 2BR 2,218 — [Emaar PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- DLD resales, May–June 2026: 2301 1BR 102.47 sq m; 2106 1BR 102.47 (sold twice); 2117 1BR 86.96; 3609 2BR 152.27; 6106 1BR 101.82; 6210 3BR 247.40; 8801 1BR 105.26; 8802 2BR 189.15; 1413 1BR 109.96 (Armani floor) — [dxboffplan](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/)
- Broker listings with unit number, approximate area and view: 2010 1BR 986 sea; 2704 2BR+study 1,639 DIFC; 2903 3BR+maid 2,333 DIFC and sea; 4302 2BR 1,778 fountain; 5103 2BR 1,778 partial fountain; 5606 1BR 1,096 fountain; 7802 2BR+maid 2,036 fountain (with 7803); 8202 2BR+maid 2,036 fountain (with 8203); 10103 4BR+maid+study 4,493 full fountain and sea — [VVS Estate](https://vvsestate.com/?s=burj+khalifa)
- An "Apartment 8202" renovation completed in April 2026 corroborates that unit number — [RBIC Home](https://rbichome.com/portfolio/renovation-in-burj-khalifa-apartment-8202/)
- Listings without unit numbers that tie size to view: 1,096 sq ft 1BR with Opera view; 548 sq ft studio with DIFC and sea view; 1,639 sq ft 2BR+study with DIFC view; 1,778 sq ft 2BR with partial fountain view — [VVS Estate listings: Opera](https://vvsestate.com/property/burj-khalifa-tower-2/), [studio](https://vvsestate.com/property/burj-khalifa-tower/), [1,639](https://vvsestate.com/property/burj-khalifa-tower-10/), [1,778](https://vvsestate.com/property/burj-khalifa-tower-11/); 2,008 sq ft 2BR+study "full fountain view from all rooms" — [Bayut listing](https://www.bayut.com/property/details-8576982.html)
- Propsearch states that DLD does not publish unit numbers "for privacy reasons", while dxboffplan shows them — [Propsearch](https://propsearch.ae/dubai/burj-khalifa); contradicted in practice by [dxboffplan](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/)

### Inferences
- Because Propsearch says DLD withholds unit numbers, the dxboffplan numbers are rated medium, not high. They are internally consistent (floor field matches the number; 8802's area equals Emaar's 9102 sheet to two decimals), which supports them.
- The same size carries different views (1,096 sq ft: fountain for 5606, Opera for another unit), so view must be stored per unit, never per type.

### Gaps
- Bayut, Property Finder and Dubizzle listings checked gave reference codes but no unit numbers.
- Only one broker publishes unit numbers; a single source's view wording is not independently verified.
- No unit numbers found for floors 37–42, 63–77, 89–90, 92–100, 102–103 or 106–108.

## Published stacking plan, unit matrix or availability chart

### Takeaway
None was found. The closest substitutes are the Armani 9–16 key plan (out of range), the 10-unit Emaar set for 91/104/105, and the DLD transaction table on dxboffplan.

### Cited Findings
- The only whole-floor diagram with unit positions is the Armani Residences key plan for levels 9–16 — [Caspian Properties](https://caspian-properties.com/floor-plan/burj-khalifa-floor-plans/)
- The only developer document giving unit number, position code and area together covers 10 apartments — [Emaar PDF](https://www.mitchellscommercialrealty.com/downloads/burj-khalifa-residences/BURJ_KHALIFA_RESIDENCES_FLOOR_PLANS.pdf)
- A per-unit DLD table exists (374 rows claimed, 10 visible) — [dxboffplan](https://dxboffplan.com/properties/burj-khalifa-residence-downtown-dubai/)
- A broker site works from "a sample of 562 units that traded in the last 10 years" with known floors but publishes no unit numbers — [mrburjkhalifa.com](https://mrburjkhalifa.com/apartments/)

### Inferences
- A defensible stacking model can be built bottom-up: (unit number → floor, position, area, beds) from DLD rows, grouped into stacks per setback tier, then positioned on the plate once one key plan per tier is obtained from an owner's SPA or from Emaar/building management.
- The broker behind mrburjkhalifa.com already holds unit-level floor data for 562 units, so a direct request may be faster than scraping.

### Gaps
- No stacking plan for floors 19–108 in any language or format.
- Full DLD unit list not retrieved (API access not permitted in this session; Dubai Pulse open data was not queried).
