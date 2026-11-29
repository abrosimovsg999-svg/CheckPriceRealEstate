# Burj Khalifa — floor-by-floor vertical zoning

Research date: 2026-11-29. Machine-readable companion: `zoning.json` (same folder; 34 contiguous ranges, integer key −3=B2, −2=B1, −1=Concourse, 0=Ground, 1…163, 164+ spire).

Source abbreviations used below (every row cites at least one):

- **OFF-AD** — official site, Architecture & Design: https://www.burjkhalifa.ae/the-tower/architecture-design/ (read in full via reader proxy; direct fetch returns 403)
- **OFF-ST** — official site, Structures: https://www.burjkhalifa.ae/the-tower/structures/ (read in full via reader proxy)
- **OFF-OB** — official site, Observation decks: https://www.burjkhalifa.ae/experiences/observation-decks/
- **OFF-LS** — official site, Luxury stays: https://www.burjkhalifa.ae/experiences/luxury-stays/
- **FS** — Emaar fact sheet PDF: https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf — **NOT read directly** (403; Wayback copy blocked). Everything attributed to FS comes from search-engine snippets only and is marked "(snippet)". Treat as medium confidence at best.
- **EN** — https://en.wikipedia.org/wiki/Burj_Khalifa (raw wikitext read; floor-plan table cites SOM and a 2009 Maktoob article "Inside the Burj Dubai")
- **RU** — https://ru.wikipedia.org/wiki/Бурдж-Халифа (raw wikitext read)
- **DE** — https://de.wikipedia.org/wiki/Burj_Khalifa (raw wikitext read; table "Stockwerknutzung" with heights)
- **CTBUH** — https://www.skyscrapercenter.com/building/burj-khalifa/3
- **GWR** — https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999
- **GN-FIRE** — Gulf News, "Crisis proof": https://gulfnews.com/uae/crisis-proof-1.559936
- **GN-LIFT** — Gulf News, elevators: https://gulfnews.com/business/property/burj-dubai-the-tallest-tower-features-worlds-highest-elevators-1.559769
- **KT** — Khaleej Times, elevators: https://www.khaleejtimes.com/uae/up-and-down-burj-dubai-in-intelligent-elevators-2
- **ABD** — Abdelrazaq (Samsung C&T), "Design and Construction Planning of the Burj Khalifa" (PDF text extracted): https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf (third-party-hosted copy)
- **ICC** — https://www.iccsafe.org/building-safety-journal/bsj-technical/a-tall-adventure-the-burj-khalifa-the-worlds-tallest-structure/
- **TBV** — tourist blog floor guide: https://thebettervacation.com/floor-guide-burj-khalifa/ (low authority; mostly mirrors EN)

Could not access: burjkhalifa.ae fact sheet PDF and facts-figures page (403 / removed in 2024 site redesign), web.archive.org (blocked by proxy), Arabic Wikipedia has no floor table, albawaba "sky lobbies" article (403), arabianbusiness "Servicing Burj" (405), CTBUH paper PDF (404), fact-sheet mirrors on docplayer/zbook/studylib (422/404/429), Bayut listings (blocked). SOM project page, Otis case study, Emporis, skyscraperpage, propsearch, Property Finder/Betterhomes/Binayah were not reached within the call budget.

## Key question 1 — Exact floor ranges by use

### Takeaway
The zoning in the brief is essentially confirmed, with the English Wikipedia table (as-of-today state) being the most consistent with the official Emaar site; the brief's ranges "111–121, 125–135, 139–154 corporate" and "109–110 mechanical" are the older (Burj Dubai-era / RU- and DE-wiki) version. Real conflicts exist only for levels 44, 77, 111, 125, 149–154 and for the label of 19–37.

### Cited Findings

Master table (confidence: H = official + ≥1 independent source agree; M = Wikipedia-only or snippet-only or minor conflict; L = single weak source / conflict unresolved).

| Level(s) | Use | Conf. | Sources | Conflicts / notes |
|---|---|---|---|---|
| B2–B1 | Parking, mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa), [FS (snippet)](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf) | Number of basements disputed — see Key question 3 |
| Concourse | Armani Hotel (lobby level); Corporate Suites entrance lobby | M | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [FS (snippet)](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | DE: "Boutique Office Lobby, Parkplätze" |
| Ground | Armani Hotel lobby | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | Residential entrance level not stated in any source read |
| 1–8 | Armani Hotel Dubai | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | GWR: 160 rooms on 1–8 |
| 9–16 | Armani Residences (144 suites, 1–2 BR) | H | [OFF-LS](https://www.burjkhalifa.ae/experiences/luxury-stays/), [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | — |
| 17–18 | Mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | Official site gives no mechanical level numbers |
| 19–37 | Residential ("The Residence") | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [FS (snippet)](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf) | RU and DE label 19–37 "Armani residences"; OFF-AD mentions only "Levels 45 to 108"; EN body text says "Floors 20 through 108" |
| 38–39 | Armani Hotel suites | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | — |
| 40–42 | Mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | Refuge area at 42 per [GN-FIRE](https://gulfnews.com/uae/crisis-proof-1.559936) |
| 43 | Sky lobby (gym, pool, jacuzzi, recreation room) | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | — |
| 44 | Residential **or** upper sky-lobby level | L | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa) vs [FS (snippet)](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf) | FS snippet: "Sky Lobby – Levels 43 to 44; 76 to 77"; OFF-AD: residences "Levels 45 to 108" |
| 45–72 | Residential | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | — |
| 73–75 | Mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | Refuge area at 75 per [GN-FIRE](https://gulfnews.com/uae/crisis-proof-1.559936) |
| 76 | Sky lobby (gym, pool incl. outdoor zero-entry pool, jacuzzi) | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | — |
| 77 | Residential **or** upper sky-lobby level | L | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa) vs [FS (snippet)](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf) | Same conflict as level 44 |
| 78–108 | Residential | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | RU (citing a documentary): level 100 entirely owned by B. R. Shetty, three ~500 m² flats — historical, unverified today |
| 109–110 | Mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | — |
| 111 | Mechanical (EN) **or** offices (RU, DE) | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa) vs [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | OFF-AD starts Corporate Suites at 112 (supports EN); refuge area at 111 per [GN-FIRE](https://gulfnews.com/uae/crisis-proof-1.559936) |
| 112–121 | Corporate Suites | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa) | — |
| 122 | At.mosphere restaurant (442 m) | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | DE body text says 123 (table says 122–123 combined) |
| 123 | Sky lobby (corporate + residents' lounges, gym, library) | H | [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | RU table mislabels 123 as "observation deck" |
| 124 | At the Top observation deck + outdoor terrace (452 m) | H | [OFF-OB](https://www.burjkhalifa.ae/experiences/observation-decks/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | — |
| 125 | At the Top observation deck, indoor (456 m) | H | [OFF-OB](https://www.burjkhalifa.ae/experiences/observation-decks/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | RU: 125–135 offices; FS snippet: Corporate Suites "125 to 154" (older state) |
| 126–135 | Corporate Suites | H | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/) | — |
| 136–138 | Mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | Refuge area at 138 per [GN-FIRE](https://gulfnews.com/uae/crisis-proof-1.559936) |
| 139–147 | Corporate Suites | H | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/) | — |
| 148 | At the Top SKY observation deck + outdoor terrace (555 m) | H | [OFF-OB](https://www.burjkhalifa.ae/experiences/observation-decks/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) | Opened 15 Oct 2014; RU still shows 139–154 offices |
| 149–151 | Corporate Suites | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa) | [TBV](https://thebettervacation.com/floor-guide-burj-khalifa/) gives no specific use |
| 152–154 | The Lounge (585 m) | H | [OFF-OB](https://www.burjkhalifa.ae/experiences/observation-decks/), [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [The National](https://thenationalnews.com/lifestyle/food/burj-khalifa-s-new-154th-floor-lounge-terrace-is-now-highest-dining-spot-in-the-world-1.825134) | Opened Feb 2019; previously corporate/office per RU, DE and OFF-AD's "112 to 154" |
| 155 | Mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | — |
| 156–159 | Communication and broadcast | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | DE claims 158–162 are private offices + mosque of Emaar chairman M. Alabbar (single secondary source, unverified) |
| 160–163 | Mechanical | M | [EN](https://en.wikipedia.org/wiki/Burj_Khalifa), [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) | DE: "160 and higher" = technical, switch cabinets, antenna electronics |
| above 163 | Spire / pinnacle maintenance levels (unoccupied) | L | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa), [OFF-ST](https://www.burjkhalifa.ae/the-tower/structures/) | Count disputed (26 or 46) — see Key question 3 |

Additional verbatim official statements:
- "Concourse Level to Level 8, and Level 38 and 39 feature the Armani Hotel Dubai … levels 9 to 16 are home to luxurious one and two-bedroom Armani Residences. Levels 45 to 108 are made up of private, ultra-luxury residences … studios, one, two, three and four-bedroom apartments." — [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/)
- "The Corporate Suites … are spread over Levels 112 to 154. They occupy 37 floors, except for Level 122, home to At.mosphere and Level 124, occupied by the tower's public observatory." — [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/)
- Fact sheet (snippet only): The Residence "Levels – 19 to 37; 43 to 72; 76 to 108"; Corporate Suites "Levels – 112 to 121; 125 to 154"; Corporate Suites/Residential Lounge – Level 123; Armani Residences 144 suites levels 9–16 — [FS](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf)
- 304-room Armani Hotel "occupies 15 of the lower 39 floors" — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa); 900 apartments, 304 hotel rooms — [CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3). DE gives 1,044 apartments including 144 Armani Residences — [DE](https://de.wikipedia.org/wiki/Burj_Khalifa).
- Setbacks: "a setback at every seventh floor"; the paper's elevation figure labels Tiers 1–9 — [ABD](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf)

### Inferences
- The official "37 floors" of Corporate Suites was written before 148 (2014) and 152–154 (2019) were converted to public venues; today's corporate floors are most likely 112–121, 126–135, 139–147, 149–151 (32 floors), matching EN.
- The seven mechanical zones in EN (17–18, 40–42, 73–75, 109–111, 136–138, 155, 160–163) match the official count of "seven double-storey height mechanical floors", which supports the EN ranges even though the official site gives no numbers.
- Levels 44 and 77 are probably the upper halves of double-height sky lobbies (FS wording) with residential units starting at 45 and 78 (OFF-AD wording "45 to 108"), but no source read states this explicitly.

### Gaps
- No primary drawing or SOM stacking diagram was read; mechanical level numbers rest on Wikipedia (citing SOM and a dead Maktoob article).
- Current (2026) use of 149–151 and whether any corporate floors have been converted since 2019 is not confirmed by an official source.
- The fact sheet PDF text itself was never read; all FS claims are from search snippets.

## Key question 2 — Skipped floor numbers and refuge floors

### Takeaway
No source read says any floor number (including 13) is skipped. Refuge-floor locations are reported three incompatible ways: at 42, 75, 111, 138 (fire-strategy reporting), "every 25 floors" (official), and "every 13 floors: G, 13, 26, 39, 52…" (Wikipedia).

### Cited Findings
- Four refuge areas "at levels 42, 75, 111 and 138"; defend-in-place strategy; pressurised exit stairs; 10 lifts usable for assisted evacuation; firefighter lifts: two up to level 111, one for 112–160 — [GN-FIRE](https://gulfnews.com/uae/crisis-proof-1.559936)
- "Specially constructed air-conditioned and pressurised refuge areas are also located every 25 floors"; stairways reinforced with fireproof concrete — [OFF-ST](https://www.burjkhalifa.ae/the-tower/structures/)
- "Pressurised, air-conditioned refuge floors are located every 13 floors (on floors G, 13, 26, 39, 52, etc.)" (citing Building.co.uk) — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa)
- A "Cigar Lounge is on the 13th floor" — [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999); contradicted by fact sheet snippet "Cigar Club – Level 1" — [FS](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf)
- 2,909 stairs from ground to level 160 — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa)

### Inferences
- A level 13 very likely exists (it is inside the continuous Armani Residences range 9–16 and is named by two independent sources).
- The 42/75/111/138 set coincides with the top level of four mechanical zones, which is consistent with refuge areas being housed in mechanical floors (~every 30 floors, loosely "every 25").

### Gaps
- No source confirms or denies skipped numbers (e.g. 13, 4) from lift-panel evidence. Mark as "no evidence of skipped floors", not as proven.
- The every-13-floors claim could not be checked against its Building.co.uk source.

## Key question 3 — Total floors, basements, concourse/ground, entrances

### Takeaway
"163 floors above ground" is the CTBUH/Guinness figure; Emaar says "160 habitable levels" and Wikipedia "154 + 9 maintenance". Basement count is inconsistent (1, 2 or 3). Three separate entry pavilions serve hotel, residences and corporate suites at three different podium levels, but only the corporate entrance (Concourse) is tied to a level in the sources read.

### Cited Findings
- 163 floors above ground, 1 below ground; 2,957 parking spaces — [CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3)
- Floor count "154 + 9 maintenance"; parking "2 subterranean levels" — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa)
- "162 floors above grade and 3 basement levels" — [ABD](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf)
- "The 200 plus storey Burj Khalifa has 160 habitable levels"; parking on B1 and B2, 3,000 spaces (snippet) — [FS](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf)
- Usable floors 163, total 189 (citing Otis); lifts reach "the 189th floor at 638 m"; top 8 levels reachable only via a narrow stair — [DE](https://de.wikipedia.org/wiki/Burj_Khalifa)
- 163 floors "not counting technical levels (46 in the spire and 2 in the foundation)" — [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа)
- B1–B3 parking (low-authority blog) — [TBV](https://thebettervacation.com/floor-guide-burj-khalifa/)
- Podium "allows access from three different sides to three different levels"; "fully glazed entry pavilions … provide separate points of entry for … corporate levels, the Armani Hotel, and the private personal residences" — [OFF-ST](https://www.burjkhalifa.ae/the-tower/structures/)
- Corporate Suites entrance lobby is at the Concourse; express lifts go to a lounge lobby at Level 123 (snippet) — [FS](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf)
- Concourse = "Boutique Office Lobby, parking"; Ground = Lobby — [DE](https://de.wikipedia.org/wiki/Burj_Khalifa)
- Reinforced concrete to level 156; structural steel braced spire from 156 up; pinnacle pipe lifted from inside — [ABD](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf)

### Inferences
- 154 (highest occupied, The Lounge) + 9 mechanical/broadcast levels (155–163) = 163 reconciles EN, CTBUH and Guinness.
- Spire levels above 163: 189 − 163 = 26 (Otis via DE) versus 46 (RU). `zoning.json` models 164–189 as spire (low confidence) and 190–209 as unknown.

### Gaps
- Which wing (there are three) each entrance pavilion faces, and the level of the residential and hotel entrances, were not found. Unknown.
- No authoritative list of spire level numbers or their heights.

## Key question 4 — Elevators

### Takeaway
57 lifts and 8 escalators (official); no passenger lift runs the full height — express cars run to sky lobbies 43, 76 and 123 where passengers change to locals. Per-group car counts and exact served-floor lists are not published in the sources read.

### Cited Findings
- "57 lifts and 8 escalators and has the world's tallest service elevator with a capacity of 5,500 kg" — [OFF-ST](https://www.burjkhalifa.ae/the-tower/structures/); 58 cars — [CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3); 54 elevators — [KT](https://www.khaleejtimes.com/uae/up-and-down-burj-dubai-in-intelligent-elevators-2); "57 (mall included)" — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa)
- Lifts are zoned; express service to sky lobbies on 43, 76 and 123, then local lifts stopping at every floor of the segment; destination-dispatch keypads — [GN-LIFT](https://gulfnews.com/business/property/burj-dubai-the-tallest-tower-features-worlds-highest-elevators-1.559769)
- Double-deck lifts (10 m/s, 12–14 persons per cab) serve At the Top on 124 and office users transferring at the 123 sky lobby — [GN-LIFT](https://gulfnews.com/business/property/burj-dubai-the-tallest-tower-features-worlds-highest-elevators-1.559769); two double-deck lifts, ~60 s to 124 — [DE](https://de.wikipedia.org/wiki/Burj_Khalifa)
- Main service lift in the central core: 504 m rise, 9 m/s; spire service lift with highest landing at 636.9 m; 24 machine-roomless Otis Gen2 units; circular observation lift serving three floors of the Armani Hotel restaurant area — [GN-LIFT](https://gulfnews.com/business/property/burj-dubai-the-tallest-tower-features-worlds-highest-elevators-1.559769), [KT](https://www.khaleejtimes.com/uae/up-and-down-burj-dubai-in-intelligent-elevators-2)
- Only the service lift runs from the first floor to the top — [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа)
- Visitors to 148 ride to 124 first, then a second lift — [DE](https://de.wikipedia.org/wiki/Burj_Khalifa)
- Firefighter lifts: two to level 111, one for 112–160; 10 evacuation-capable lifts — [GN-FIRE](https://gulfnews.com/uae/crisis-proof-1.559936)
- The central core houses all vertical transportation except the egress stairs in each wing — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa)
- Top speed 10 m/s (the "18 m/s" figure is a common error) — [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа), [CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3)

### Inferences
- Local zones implied by the sky lobbies: G–43 zone (hotel/Armani/residences 19–37), 43–76 (residences 44–72), 76–108 (residences 77–108), 123-based corporate zone (112–154). The split of the corporate locals above/below 123 is not documented.

### Gaps
- Number of cars per group, shaft positions, and the exact stops of the main service lift (504 m rise; top stop level not given) are unknown. The brief's "level 138" service-lift detail was not found in any source.
- Otis's own case-study page was not reached.

## Key question 5 — Amenities per floor

### Takeaway
Resident amenities sit in the three sky lobbies (43, 76: pool, jacuzzi, gym, recreation room; 123: gym, lounges, library); "The Club" is a separate four-storey health facility (not a tower level in the sources read).

### Cited Findings
- Sky lobbies 43, 76, 123 have fitness facilities; 43 and 76 also have jacuzzis, swimming pools and recreational rooms — [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/)
- Four pools: level 43, level 76, rooftop of The Club and one inside it; The Club is four storeys with spa and two gyms; library on 123; Armani Hotel has its own pool, library, spa, gym — [GWR](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999)
- Outdoor zero-entry pool on level 76 — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa)
- Level 123 sky lobby has two lounges, one for Corporate Suites staff and one for residents (search snippet of albawaba article; page itself 403) — [albawaba](https://www.albawaba.com/step-zone-relaxed-luxury-burj-khalifa%E2%80%99s-elegantly-designed-%E2%80%98sky-lobbies%E2%80%99-377941)
- Library – Level 123; Cigar Club – Level 1; pools at The Club (concourse and roof), L43, L76 (snippet) — [FS](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf)
- RU: 43 and 76 have gyms, pools, viewing terraces with jacuzzi — [RU](https://ru.wikipedia.org/wiki/Бурдж-Халифа)

### Inferences
- "Burj Club" in the brief corresponds to "The Club" (the name used by GWR and the fact sheet); no source read uses "Burj Club".

### Gaps
- Exact location of The Club (annex/podium level) and Armani/SPA level within floors 1–8 were not found. Unknown.

## Key question 6 — Heights of key levels and floor-to-floor heights

### Takeaway
Official heights exist only for the public venues; other per-level heights come from an uncited German Wikipedia table. No published floor-to-floor heights were found.

### Cited Findings
| Level | Height above ground | Source |
|---|---|---|
| B (basement) | −3.20 m (uncited) | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| Concourse | 4.00 m (uncited) | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| Ground | 10.00 m (uncited; datum unclear) | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| 43 | 162.30 m | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| 76 | 271.30 m | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| 122 | 442 m ([EN](https://en.wikipedia.org/wiki/Burj_Khalifa)); 441.30 m ([DE](https://de.wikipedia.org/wiki/Burj_Khalifa)) | — |
| 123 | 446.10 m | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| 124 | 452 m ([EN](https://en.wikipedia.org/wiki/Burj_Khalifa)); 452.10 m ([DE](https://de.wikipedia.org/wiki/Burj_Khalifa)) | — |
| 125 | 456 m | [OFF-OB](https://www.burjkhalifa.ae/experiences/observation-decks/) |
| 148 | 555 m ([EN](https://en.wikipedia.org/wiki/Burj_Khalifa)); 555.70 m ([DE](https://de.wikipedia.org/wiki/Burj_Khalifa)) | — |
| 152–154 | 585 m ([OFF-OB](https://www.burjkhalifa.ae/experiences/observation-decks/)); highest occupied floor 584.5 m ([CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3)); "top floor 585.4 m" ([EN](https://en.wikipedia.org/wiki/Burj_Khalifa) infobox) | — |
| 155 | 589.30 m | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| 160 | 621.30 m ("160 and higher from 621.30") | [DE](https://de.wikipedia.org/wiki/Burj_Khalifa) |
| Highest lift landing (spire) | 636.9 m ([KT](https://www.khaleejtimes.com/uae/up-and-down-burj-dubai-in-intelligent-elevators-2)); 638 m ([DE](https://de.wikipedia.org/wiki/Burj_Khalifa)) | — |
| Architectural top | 828 m; tip 829.8 m | [CTBUH](https://www.skyscrapercenter.com/building/burj-khalifa/3) |

- Concrete pumped to 601 m — [OFF-AD](https://www.burjkhalifa.ae/the-tower/architecture-design/); 606 m per Putzmeister via [DE](https://de.wikipedia.org/wiki/Burj_Khalifa). Highest façade installation 512 m — [OFF-ST](https://www.burjkhalifa.ae/the-tower/structures/).
- Spire: "over 200 metres", 4,000+ t steel — [OFF-ST](https://www.burjkhalifa.ae/the-tower/structures/); antenna spire 242.5 m, central pinnacle pipe 200 m / 350 t — [EN](https://en.wikipedia.org/wiki/Burj_Khalifa); spire bracing reaches "approximately 750 meter" — [ABD](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf).
- Slabs 200–300 mm two-way RC flat plates on residential/hotel floors — [ABD](https://cdn.shopify.com/s/files/1/0551/4300/6301/files/BURJ-1.pdf)

### Inferences
- Derived average storey heights from the DE figures (arithmetic only, not published values): L43→L76 = 109.0 m / 33 storeys ≈ 3.30 m; L76→L123 = 174.8 m / 47 ≈ 3.72 m (includes mechanical 109–111); L124→L125 = 3.9–4.0 m; L125→L148 ≈ 99.7 m / 23 ≈ 4.33 m; L148→L155 = 33.6 m / 7 = 4.8 m; L155→L160 = 32.0 m / 5 = 6.4 m.

### Gaps
- No published floor-to-floor heights by use type (hotel, residential, office, mechanical) were found; a 3D model must interpolate between the anchor heights above.
- The DE per-level heights carry no inline citation and the ground datum (10.00 m) is ambiguous; treat sub-metre precision as low confidence.
