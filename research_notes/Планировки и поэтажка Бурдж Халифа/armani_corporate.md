# Burj Khalifa: Armani Residences, Armani Hotel, Corporate Suites and public venues (floor plans and unit structure)

Compiled 2026-11-29. Machine-readable companions in the same folder: `armani_corporate_units.json`, `armani_corporate_sources.json`.
Downloads (untrusted data) are in `/tmp/claude-0/-home-user-CheckPriceRealEstate/86475c8c-c003-5136-886d-0e880c3dc9f2/scratchpad/floorplans_armani_corp/`.

Confidence labels: **high** = official/primary document read directly; **medium** = one broker/portal source or consistent secondary sources; **low** = search snippet only, or sources conflict.

Blocked during research: burjkhalifa.ae (403), web.archive.org (blocked by the session proxy and by WebFetch, although snapshots exist), the 2021 armanihotels.com PDFs (Residences brochure now redirects to a news page; Hotel fact sheet and General brochure 404), bayut.com HTML via curl (503; WebFetch and images.bayut.com work), famproperties.com (503), commercialproperty.ae (503), alabbargroup.com (403), expired Dubizzle listings (404).

## Armani Residences (levels 9–16): count, types, areas, numbering, units per floor, wing/view

### Takeaway
The official figures are 144 one- and two-bedroom suites on levels 9–16; Bayut publishes exactly 18 layouts ("Suite 01"–"Suite 018": twelve 1BR, six 2BR), which matches 144 ÷ 8 floors = 18 per floor. No public source gives per-layout areas, door numbers, a whole-floor plate or a suite-to-wing map.

### Cited Findings
- "Armani Residences (144 suites), Levels – 9 to 16"; "the 144 one and two-bedroom suites" (high) — [Emaar fact sheet, dxboffplan mirror](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf); local copy `dxboffplan_bk_fact_sheet.pdf`
- Residents get Armani Hotel services: concierge, 24/7 room service, housekeeping, library, spa, gym, pool (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- Official size range 100–200 sq m (low: search snippet of armanihotels.com press text; page no longer served) — [armanihotels.com brochure URL](https://www.armanihotels.com/wp-content/uploads/2021/11/Armani-Residences-Brochure.pdf)
- 1BR 986–1,263 sq ft; 2BR 1,926–2,237 sq ft; all furnished (medium) — [Bayut building guide](https://www.bayut.com/buildings/armani-residence)
- Bayut lists 18 floor plans for "Armani Hotel and Residences": 1BR/2 bath = Suite 01, 02, 03, 05, 08, 010, 013, 14, 15, 016, 017, 018; 2BR/3 bath = Suite 04, 06, 07, 9, 11, 12. No areas on the plan pages (medium) — [Bayut floor plans](https://www.bayut.com/floorplans/dubai/downtown-dubai/armani-hotel-and-residences/)
- Bayut also has a plan named "Unit 17 FLOOR 9-16", 1BR/2 bath, filed under building "Burj Khalifa" (medium) — [Bayut details-51817](https://www.bayut.com/floorplans/details-51817.html)
- Downloaded and viewed all 36 Bayut images (ids 73167952–73167987; 3D = the thumbnail id on the index page, 2D = that id minus 1). What the drawings show: curved facades and curved internal partitions; 1BR plans have entrance, powder room, kitchen with mini bar, living/dining, bedroom with dressing and bath (several with a round tub at the glazing); 2BR plans add foyer and store. Suite 9 is a symmetric wing-tip unit with living room at the tip, two bedrooms and a study. No dimensions, areas or north arrow on any drawing (medium) — [Suite 9 2D image](https://images.bayut.com/thumbnails/73167960-800x600.jpeg); local `bayut_armani_fp_*.jpg`
- Image 73167988 is a generic rectangular 2BR with maid room and balconies, i.e. not an Armani layout; it is not paired with any suite and should be ignored — [image](https://images.bayut.com/thumbnails/73167988-800x600.jpeg)
- A 1BR listing: 1,051 sq ft, Dubai Fountain view, unit number not published (medium) — [Bayut details-5284693](https://www.bayut.com/property/details-5284693.html)
- Brokers refer to "07 series" (2BR, fountain view, about 1,926 sq ft) and "09 series" (2BR corner, fountain and opera views, about 2,172 sq ft) (low: search snippets; listing page returned 404) — [Dubizzle 07 series listing](https://www.dubizzle.com/property-for-rent/residential/apartmentflat/2026/4/10/2br-fountain-view-suite-in-armani-07-se-2-273437/)
- Conflicts: one aggregator says floors 9–15 / "7 floors, 144 units"; the fact sheet and most sources say 9–16 (low: search snippet; which aggregator said it was not pinned down, fazwaz is one candidate) — [fazwaz](https://fazwaz.ae/projects/united-arab-emirates/dubai/downtown-dubai/burj-khalifa-area/armani-residence)

### Inferences
- 18 suites per floor (12 × 1BR + 6 × 2BR), hence 96 × 1BR and 48 × 2BR in total, if every floor 9–16 repeats the same plan. Medium confidence; no official stacking plan confirms it.
- The "series" language plus Bayut's "Suite NN" names suggest a two-digit position 01–18 repeated on each floor. Door numbers of the form floor+position (907, 1609) are plausible but unverified; do not present "901–918" as fact.
- The 07 and 09 positions being 2BR in both Bayut and broker ads is a small cross-check that Bayut's suite numbers are real position numbers.

### Gaps
- Area of each of the 18 layouts: not published anywhere reachable.
- Door-number format and any individually verified (unit, level, area) tuple: none found; portals hide unit numbers.
- Whole-floor plate for levels 9–16 and which positions sit in which wing / face which view: not found.
- The official Armani Residences brochure PDF exists in the Wayback Machine (snapshot 20240626191211) but could not be opened from this environment; it is the first thing to retrieve manually.

## Armani Hotel Dubai (concourse–level 8, levels 38–39): rooms, categories, venues

### Takeaway
Official sources give 160 keys on concourse, ground, levels 1–8 and 38–39, and 11 current categories from 45 to 390 sq m; no public source maps categories or room numbers to floors. The hotel is reported closed for refurbishment since April 2026.

### Cited Findings
- "Armani Hotel Dubai (160 rooms), Levels – concourse, ground, and Levels 1 to 8; 38 to 39" (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- Current official categories and sizes (high): Deluxe Room 45 sq m / 484 sq ft; Premiere Room 70 / 753; Premiere Suite 95 / 1,023 (also with balcony); Fountain View Suite 80 / 861 (also with balcony); Executive Suite Fountain View 95 / 1,023; Ambassador Suite 150 / 1,615 (also with balcony); Signature Suite 235 / 2,530; Dubai Suite 390 / 4,198 — [armanihotels.com rooms and suites](https://www.armanihotels.com/en/hotels/armani-hotel-dubai/rooms-and-suites)
- Partial counts: 24 Deluxe Rooms, 3 Ambassador Suites with Balcony, 5 Signature Suites, 1 Dubai Suite (low: search snippet of the official fact sheet PDF, which now returns 404; other categories' counts not visible) — [Armani Hotel Dubai Fact Sheet](https://www.armanihotels.com/wp-content/uploads/2021/11/Armani-Hotel-Dubai-Fact-Sheet.pdf)
- Signature Suites on levels 38 and 39; Dubai Suite on the 39th floor (low: travel-site search snippets; the exact site was not pinned down, this review is one candidate) — [businessclass.com review](https://www.businessclass.com/en-gb/hotel/review/Armani-Hotel-Dubai); Dubai Suite 4,198 sq ft, two bedrooms — [Elite Traveler](https://elitetraveler.com/travel/destination-guides/top-100-suites-2020/armani-dubai-suite-armani-hotel-dubai)
- Armani/SPA on Level 3; Cigar Club on Level 1 (high for spa, medium for cigar club) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf); contradicted on the cigar lounge ("13th floor") by [Guinness World Records](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999)
- Current dining: Armani/Ristorante, Armani/Mediterraneo, Armani/Amal, Lobby, Twilight Bar; no levels given — [armanihotels.com dine](https://www.armanihotels.com/en/hotels/armani-hotel-dubai/dine). Emaar additionally lists Armani/Hashi, Armani/Deli, Armani/Lounge and says the hotel "spans eleven floors" — [emaar.com](https://www.emaar.com/en/armani-hotel-dubai)
- The hotel closed for full refurbishment in April 2026, reopening scheduled for Q4 2026 (medium) — [Propsearch](https://propsearch.ae/dubai/burj-khalifa)
- Older category names conflict: "Armani Classic" at 70 or 50 sq m, "Fountain Suite" at 150 sq m on level 5, Ambassador at 150 or 235 sq m (low) — [dnata Travel](https://www.dnatatravel.com/v2/hotels/united-arab-emirates/dubai/dubai/armani-hotel-dubai.html)

### Inferences
- Floor count conflict (12 levels in the fact sheet vs "eleven floors" on emaar.com) probably comes from whether concourse/ground are counted; Wikipedia's "304 rooms" is 160 hotel keys + 144 residences.
- "Armani Classic" appears to be the former name of the 70 sq m "Premiere Room".

### Gaps
- Rooms per floor, room numbering and category-to-floor mapping: not public.
- Levels of each restaurant: not stated by any official page reached.
- Full category counts (the fact sheet PDF is offline; Wayback blocked).
- Whether categories or counts change after the 2026 refurbishment.

## Corporate Suites / offices (levels 112–154): levels, floor plates, numbering, verified tuples

### Takeaway
Corporate Suites are whole-floor, shell-and-core offices (one owner per floor, officially "37 floors"); the only level-tied plate areas found are 8,807 sq ft for each of levels 128–134 (Emaar plan) and 11,187 sq ft for level 114 (broker). No office unit numbers appear in any public source, and the official "37" cannot be reconciled with published level tables.

### Cited Findings
- "The Corporate Suites (37 floors), Levels – 112 to 121; 125 to 154"; "They occupy 37 floors, with the top three floors merged into a single office"; entrance lobby at the Concourse; express lifts to a lounge lobby at Level 123; "over 300,000 square feet of prime office space" (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- Secondary level table: corporate suites 112–121, 126–135, 139–147, 149–151; At.mosphere 122; sky lobby 123; At the Top 124–125; mechanical 136–138; At the Top SKY 148; The Lounge 152–154 (medium) — [Wikipedia](https://en.wikipedia.org/wiki/Burj_Khalifa)
- Emaar brochure page, read from the drawing: "Level 128 to 134 – Corporate Suites – Total area: 8,807 Sqft". Sold shell and core; ceiling height minimum 3,100 mm, up to 3,600 mm; up to 75 mm floor build-up; fully sprinklered; "Elevator Lobbies are unfinished and form part of the Corporate Suites allotment"; layout shown is illustrative. The plan shows a triangular central core with three passenger lifts and two service lifts, and three terraces at the lobe junctions; legend of 22 room types (reception, majlis, executive suite, conference, pantry, etc.) (high) — [JLL-hosted plan image](https://res.cloudinary.com/global-demand-gen-prod/image/upload/t_main/olm-global/properties/ae/337751/floorplans/lvl128to-134.jpg); local `jll_337751_lvl128to134.jpg`
- Level 130: about 8,800 sq ft (817.55 sq m), shell and core, about 14 parking spaces, AED 320–350 per sq ft rent, service charge AED 75 per sq ft (high) — [JLL listing](https://property-mena.jll.com/en-ae/rent-office/office-for-rent-337751); [JLL brochure PDF](https://s3-eu-west-1.amazonaws.com/agents-society-assets-files/pdf/82d721d3ee375a7213fcf484b984e87e.pdf); local `jll_337751_brochure.pdf`
- Level 114: full-floor office 11,187.15 sq ft (1,039.32 sq m), 18 parking spaces (medium) — [Bayut details-4563067](https://www.bayut.com/property/details-4563067.html)
- "Level 128 to 134", 8,445 sq ft, shell and core (low: conflicts with 8,807 on the Emaar plan for the same band) — [Bayut details-5940004](https://www.bayut.com/property/details-5940004.html)
- Full floor 11,354 sq ft (heading says 11,355), 18 parking, "one of 37 full-floor offices", level not stated (medium) — [Bayut details-6002464](https://www.bayut.com/property/details-6002464.html)
- Full floor 6,073 sq ft, 10 parking, level not stated (medium) — [Bayut details-6657565](https://www.bayut.com/property/details-6657565.html); same size at AED 51M — [Dubizzle](https://dubai.dubizzle.com/property-for-sale/commercial/office/2025/8/15/burj-khalifa-corporate-suite-shell-and--2-411071/). A search snippet attributes "floor 139" to a 6,073 sq ft listing (low, unconfirmed)
- Full floor 4,527 sq ft, "very high floor", "555m", 7 parking, level not stated (medium) — [Bayut details-4328186](https://www.bayut.com/property/details-4328186.html)
- Current sale listings: 6,073; 5,374/5,375; 6,286; 8,445 sq ft; none shows level or unit number (medium) — [Property Finder](https://www.propertyfinder.ae/en/commercial-buy/dubai/offices-for-sale-downtown-dubai-burj-khalifa-area-burj-khalifa.html)
- A 6,073 sq ft office was marketed in Feb 2025 as the "world's highest office" (medium) — [Propsearch](https://propsearch.ae/dubai/burj-khalifa)
- 12,706 sq ft office "above level 100" (low: search snippet, listing not opened) — [Bayut details-8580035](https://www.bayut.com/property/details-8580035.html)

### Inferences
- Plates step down with height: about 11,200–11,350 sq ft (level 114 band, 18 parking), 8,807 (128–134, 14 parking), about 6,000–6,300 (10 parking), about 5,375, about 4,527 (7 parking). Only the first two are tied to levels by a source; the rest must stay "level unknown" in the model.
- Photos of the 6,073 sq ft floor show an outdoor observation terrace immediately below the windows, which would fit a floor just above the level-148 deck (149–151); this conflicts with the unconfirmed "139" field. Low confidence either way.
- The official "37 floors" does not match any public table: Wikipedia's ranges give 32 office levels (35 with 152–154, now The Lounge). The model should show level bands, not claim a list of 37.
- Whole floors only; nothing indicates developer subdivision. Parking allocation appears to scale with plate size.

### Gaps
- Office unit numbering (for example "Office 13501"): no instance found.
- Plate areas for 112–113, 115–121, 125–127, 135, 139–147, 149–154; the remaining pages of the Emaar Corporate Suites brochure (the 128–134 page shows it exists) were not found.
- Which levels make up the official 37, and current use of 149–151.
- Official burjkhalifa.ae level list (403; Wayback snapshot 20250907185522 exists but was unreachable).

## Public venues, sky lobbies, The Club, The Offices, stacking plan

### Takeaway
Venue levels are well established for 122, 123, 124–125, 148 and the sky lobbies at 43 and 76; The Club and The Offices are annex buildings beside the tower, not tower floors. No stacking plan for any of these zones is published.

### Cited Findings
- At.mosphere on Level 122: over 210 guests; lounge 130 seats plus private area for 35 (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- At the Top on Levels 124 and 125; At the Top SKY on Level 148 at 555 m with outdoor terrace and premium lounge (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- The Lounge on 152–154, opened 18 Feb 2019 at 585 m (medium) — [Wikipedia](https://en.wikipedia.org/wiki/Burj_Khalifa); Guinness says "154th floor" — [Guinness World Records](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999)
- Level 123: "The Corporate Suites/Residential Lounge" and Library; sky lobbies on 43, 76 and 123 (official ranges "43 to 44; 76 to 77") (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- Sky lobbies 43 and 76: swimming pool, fitness facilities with jacuzzi, recreation room for gatherings; Level 76 pool "world's highest" at the time (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- Five pools: Armani Hotel, The Club (Concourse), The Club rooftop, Level 43, Level 76; health club is "The Club – annexure" (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf); The Club is a four-storey facility with two gyms (medium) — [Guinness World Records](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999)
- The Residence lobby contains Downtown Deli (gourmet/convenience store) and the "World Voices" installation (196 cymbals) (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf)
- "The Offices" is a connected 12-storey annex of office space (low: search snippet) — [daleeeel](https://daleeeel.com/en-ae/location/1957/burj-khalifa-dubai); Wikipedia mentions a 6-storey addition to the office annex — [Wikipedia](https://en.wikipedia.org/wiki/Burj_Khalifa)
- "The Annex, Burj Khalifa" is a separate events venue adjoining the tower, unveiled 2015 (low: snippet) — [Zawya](https://www.zawya.com/en/press-release/emaar-unveils-avant-garde-the-annex-burj-khalifa-the-citys-most-prestigious-events-venue-nnmmuk76)
- Parking: 3,000 spaces on B1 and B2 (high) — [Emaar fact sheet](https://dxboffplan.com/wp-content/uploads/2018/10/Burj-Khalifa-Fact-Sheet.pdf); Propsearch counts three basement levels and 167 storeys — [Propsearch](https://propsearch.ae/dubai/burj-khalifa)
- "Burj Club" appears only as a dining venue in a ticket combo; no level given (low) — [The Better Vacation](https://thebettervacation.com/dubai/floor-guide-burj-khalifa/)
- Mechanical bands 17–18, 40–42, 73–75, 109–111, 136–138, 155, 160–163; broadcast 156–159 (medium) — [Wikipedia](https://en.wikipedia.org/wiki/Burj_Khalifa)

### Inferences
- "The Offices" answer for the broker: yes, a separate low-rise annex beside the tower, distinct from the Corporate Suites on levels 112–154; storey count is uncertain (12 vs a 6-storey addition).
- The Lounge at 152–154 occupies what the fact sheet described as the top three office floors "merged into a single office".
- "Burj Club" is probably the commercial name of The Club annex with its rooftop venue, but no source reached states this.

### Gaps
- No stacking plan for Armani Residences, the hotel or Corporate Suites.
- Residents' lounge level conflicts (fact sheet: 123; one Bayut ad: 124).
- Amenity detail for the Level 123 lounge beyond library/lounge; whether level 44 and 77 hold amenities or only lift lobbies.
- Storeys, floor plates and unit list of The Offices annex.
