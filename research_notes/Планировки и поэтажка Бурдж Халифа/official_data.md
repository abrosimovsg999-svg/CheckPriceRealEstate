# Official and open data sources that enumerate real Burj Khalifa units

Retrieved 2026-11-29. Machine-readable outputs in this folder:

- `units_from_records.json` / `units_from_records.csv`: 1,114 registered units, one row each.
- `dld_units_burj_khalifa_raw.csv`: the untouched DLD rows (all 47 columns, 1,142 rows including 28 excluded ones).
- `floor_bands_from_records.json`: units per floor and suffix range per floor band.
- `official_counts.json`, `service_charges_mollak.json`, `data_sources.json`.
- `unregistered_burj_dubai_project1151_rows.json`: 28 rows excluded from the inventory (see Q1 Gaps).

Raw downloads and scripts are in `/tmp/claude-0/-home-user-CheckPriceRealEstate/86475c8c-c003-5136-886d-0e880c3dc9f2/scratchpad/dld_data/` and `/tmp/claude-0/-home-user-CheckPriceRealEstate/86475c8c-c003-5136-886d-0e880c3dc9f2/scratchpad/scripts/` (session-temporary).

## Q1. DLD open data: does the Units dataset list the tower's units, and can it be pulled?

### Takeaway
Yes. The DLD `dld_units-open` dataset carries unit number, floor, rooms, area and parking bays, and a full copy was pulled through a public GitHub mirror: 1,114 registered units on the Burj Khalifa plot, 1,078 of them in the tower itself. The official Dubai Pulse download could not be reached from this environment, so the copy is third-party, but it was cross-checked against 147 official DLD transactions of 2026 and every one matched.

### Cited Findings
- The Units dataset is published as `Units.csv` (about 797 MB, last updated 24 Sep 2025 per search snippet) and lists `unit_number`, `unit_balcony_area`, `unit_parking_number`, `floor`, `rooms`, `actual_area`. — [Dubai Pulse dld_units-open](https://www.dubaipulse.gov.ae/data/dld-registration/dld_units-open) (page itself not reachable here; fields confirmed from the mirror's actual schema)
- A GitHub project republishes the whole file weekly as a SQLite database (`dld_units.db.gz`, release tag `latest-data`), described as "all 46 DLD columns" for 2.3M+ freehold units. — [r6393480-cpu/dld-unit-finder](https://github.com/r6393480-cpu/dld-unit-finder)
- Downloaded copy: 370,891,423 bytes gzip, 1.51 GB unpacked, 2,383,452 rows, `load_timestamp` 2026-10-22, newest `creation_date` 2026-10-21. — [release asset](https://github.com/r6393480-cpu/dld-unit-finder/releases/download/latest-data/dld_units.db.gz)
- The direct CSV URL used by that tool is `https://www.dubaipulse.gov.ae/dataset/85462a5b-08dc-4325-9242-676a0de4afc4/resource/7d4deadf-c9bc-47a4-85de-998d0ce38bf3/download/units.csv` (not tested here). — [convert_csv_to_db.py](https://raw.githubusercontent.com/r6393480-cpu/dld-unit-finder/HEAD/convert_csv_to_db.py)
- Columns in the copy: `property_id, area_id, zone_id, area_name_en/ar, land_number, land_sub_number, building_number, unit_number, unit_balcony_area, unit_parking_number, parking_allocation_type(+_en/_ar), common_area, actual_common_area, floor, rooms, rooms_en/ar, actual_area, property_type_id/_en/_ar, property_sub_type_id/_en/_ar, parent_property_id, grandparent_property_id, creation_date, munc_zip_code, munc_number, parcel_id, is_free_hold, is_lease_hold, is_registered, pre_registration_number, master_project_id/_en/_ar, project_id, project_name_en/ar, land_type_id/_en/_ar, load_timestamp`. — [release asset](https://github.com/r6393480-cpu/dld-unit-finder/releases/download/latest-data/dld_units.db.gz)
- There is no building-name column. The tower is identified by `project_id` 1462 "BURJ KHALIFA TOWERS" (1,078 rows) and 434404087 "THE RESIDENCE | Burj Khalifa" (35 rows), both on `land_number` 155, `munc_zip_code` 345, `munc_number` 829, `parcel_id` 3450829, `area_id` 390, master project "DownTown Dubai". One further row on the same plot has an empty project name (shop `3FR01`). — same file
- DLD area "Burj Khalifa" (area 390; gateway codes A-390 and C-18) covers all of Downtown: the 2026 transaction pull for C-18 returned 3,413 rows across dozens of projects, of which 147 are the tower. — [DLD open data gateway](https://gateway.dubailand.gov.ae/open-data/transactions)
- The DLD website's own open-data API works without key or captcha for transactions, rents, lands and lookups, but only serves the current calendar year (every earlier date window returned 0 rows) and has no unit number, floor or building name. `PROPERTY_ID` is always 0. — [DLD Real Estate Data page](https://dubailand.gov.ae/en/open-data/real-estate-data/)
- The gateway's `units` and `buildings` endpoints returned an empty result for every parameter set tried; the web page sends those calls through a reCAPTCHA proxy. The web grid has no unit-number column. — [publicData.js](https://dubailand.gov.ae/scripts/publicData.js?v=10)
- Validation: all 147 tower transactions of 2026 from the official gateway match a registry unit on `ACTUAL_AREA`, and all 147 match on parking bay numbers (e.g. "B1-4121,B1-4122"). — [DLD open data gateway](https://gateway.dubailand.gov.ae/open-data/transactions)
- Two transaction mirrors were also pulled; neither has unit numbers. 2,443 tower sale rows (1,382,848 total, to 2026-11-02, CC BY 4.0) — [dubairealestatedata on Hugging Face](https://huggingface.co/datasets/dubairealestatedata/dubai-real-estate-sales-transactions); 3,217 tower rows of all procedure types, 2009-05-11 to 2024-08-16 — [viewit-ai/full-dubai-pulse](https://huggingface.co/datasets/viewit-ai/full-dubai-pulse)
- Building names used in DLD transactions for the tower: "Burj Khalifa" and "Burj Khalifa Residences". — [dubairealestatedata on Hugging Face](https://huggingface.co/datasets/dubairealestatedata/dubai-real-estate-sales-transactions)
- Licence: the re-publisher states DLD open data is published via Dubai Pulse under CC BY 4.0. — [LICENSE.md](https://huggingface.co/datasets/dubairealestatedata/dubai-real-estate-sales-transactions/resolve/main/LICENSE.md)

### Inferences
- The mirror is a faithful copy of DLD data for this building: 147 of 147 independent official records match on two fields.
- Transactions cannot be joined to units by ID in open data. They can be joined by parking bay number (unique per unit) for current-year gateway rows, and by floor + area for sources that expose floor.
- Within the tower, the same `actual_area` repeats up a stack: the 1,038 tower flats have only 88 distinct areas.

### Gaps
- Dubai Pulse itself was unreachable: every request to `dubaipulse.gov.ae` and to `web.archive.org` ended with `curl: (35) Recv failure: Connection reset by peer`; WebFetch got HTTP 503. File size, update date and licence text on the official page were not read first-hand.
- To get the official file: open the Dubai Pulse page in a browser, download `Units.csv`, filter `project_id` in (1462, 434404087) or `munc_number` = 829 with `munc_zip_code` = 345. The result should reproduce `dld_units_burj_khalifa_raw.csv`.
- 28 rows with project 1151 "BURJ DUBAI" (land 147, `is_registered` 0, created 2009-04-27, building "BD M Burj Dubai T1/T2") were excluded. Their unit numbers overlap the tower's but areas, bedrooms and balconies do not match, so they describe a different building. Which building is unknown.
- 893 of 1,114 rows have an empty `creation_date`.

## Q2. Third-party transaction tools: which expose per-unit history?

### Takeaway
None of the tools reached gives unit numbers for free. Propsearch and PropertyIndex show floor per transaction, which combined with area pins most transactions to one or a few registry units.

### Cited Findings
- Propsearch shows per-transaction floor, size, room type, price and DLD project, and states: "the unit number and personal details of the buyers(s) and seller(s) are not published by the Land Department for privacy reasons." 7 of 50 records are visible without the free Pro login. — [Propsearch Burj Khalifa](https://propsearch.ae/dubai/burj-khalifa)
- The 7 visible records (20 Nov 2026, portfolio mortgage) are floor 15 / 97.02 sqm 1-bed, floor 12 / 110.08 sqm 1-bed, and floor 98 / 173.54, 188.87, 253.44, 271.56, 247.40 sqm. — [Propsearch Burj Khalifa](https://propsearch.ae/dubai/burj-khalifa)
- PropertyIndex has a "PIX Unit History" picker by building and floor that follows one unit "through every registered owner and tenant"; unit number, price and PSF columns are marked Pro. — [PropertyIndex Burj Khalifa Area](https://www.propertyindex.ae/dubai/downtown-dubai-burj-khalifa-area)
- YallaValue is reported to list a unit-number table with sale prices and dates (Unit 1901, Unit 1905) and "899 apartments over 107 floors". — [YallaValue](https://yallavalue.com/dubai/downtown-dubai/burj-khalifa) (search snippet only; page returned 403)
- Property Finder publishes cleaned transactions per building, with separate pages for "Burj Khalifa Zone 2B" and "Zone 3". — [Property Finder transactions](https://www.propertyfinder.ae/en/transactions/buy/dubai/downtown-dubai-burj-khalifa-area-burj-khalifa) (search listing only; curl got HTTP 202 with empty body)
- Blocked for automated access: Bayut transactions (HTTP 503), DXB Interact (HTTP 403), FAM Properties (HTTP 503). — [Bayut](https://www.bayut.com/property-market-analysis/transactions/dubai/downtown-dubai/burj-khalifa/), [DXB Interact](https://dxbinteract.com/)

### Inferences
- Floor + area is a workable join key: each of the 7 Propsearch records resolves to exactly one registry unit (1518, 1210, 9807, 9806, 9805, 9804, 9803 in the order listed above).

### Gaps
- Property Monitor, REIDIN and Data Guru were not tested (subscription or bot-protected).
- No CSV or API export was found on any third-party tool.

## Q3. Official counts and identifiers to validate against

### Takeaway
The registry reproduces the published counts closely: 144 flats on floors 9-16 (Armani Residences) and 894 flats on floors 19-107 against the commonly quoted "900 residences". Corporate floors are registered as 33 whole-floor office units, against a published 37 floors. Makani number was not found.

### Cited Findings
- Registry counts (snapshot 2026-10-22): 1,038 tower flats; 33 offices; 6 shops; 1 hotel volume; 1 sized partition; plus 35 flats in "THE RESIDENCE | Burj Khalifa". — [dld_units-open via mirror](https://github.com/r6393480-cpu/dld-unit-finder/releases/download/latest-data/dld_units.db.gz)
- Floors 9-16: 18 flats per floor, 144 total, 96 one-bed (91.57-112.17 sqm) and 48 two-bed (178.96-201.98 sqm), all created 2013-01-17. — same file
- Floors 19-107: 894 flats: 28 studios (50.73-50.91 sqm), 266 one-bed (76.74-130.62), 463 two-bed (132.67-221.85), 109 three-bed (215.81-271.56), 26 four-bed (366.13-932.93), 2 five-bed (605.17 and 1,949.03). No registered units on floors 17-18, 38-42, 73-75, 108-111. — same file
- Offices: one unit per floor on 112-121, 126-135, 139-147, 149-151 and 160 (420.61-2,071.64 sqm). "Shop" sub-type units on 122, 125, 148, 152, plus `GRD-T1-057` and `3FR01`. — same file
- The hotel is one registered unit, `V1-6 HOTEL`, 96,261.76 sqm (created 2024-08-19); individual hotel rooms are not DLD units. `V3-BURJ CLUB` is a 13,400.73 sqm sized partition. — same file
- "The first 39 floors are occupied by the Armani Hotel which contains 160 guest rooms and 144 residences." — [Propsearch](https://propsearch.ae/dubai/burj-khalifa)
- Official fact sheet lists "The Corporate Suites (37 floors)" and "Armani Hotel Dubai (160 rooms)". — [Burj Khalifa FACT-SHEET.pdf](https://www.burjkhalifa.ae/en/assets/FACT-SHEET.pdf) (search snippet only; PDF returned 403)
- "900 residences spread over levels 19-108." — [Guinness World Records](https://www.guinnessworldrecords.com/news/2022/8/what-its-like-to-live-inside-the-worlds-tallest-building-712999) (search snippet)
- "THE RESIDENCE | Burj Khalifa" is a separate 14-storey residential building of three-, four-, five- and seven-bedroom apartments, DLD project value AED 310,347,000. — [Propsearch The Residence Burj Khalifa](https://propsearch.ae/dubai/the-residence-burj-khalifa)
- DLD plot: land 155, municipality number 345-829, parcel 3450829, land type Commercial. Master land 147 (parcel 3450002) is "Main Land_EMAAR_BURJ KHALIFA", 28,973,895 sq (unit not stated). — [DLD lands gateway](https://gateway.dubailand.gov.ae/open-data/lands)
- Manager: EMAAR COMMUNITY MANAGEMENT (L.L.C). Owners' fund accounts: "BURJ KHALIFA GENERAL FUND ACC" and "BURJ KHALIFA RESERVE FUND ACC" at Abu Dhabi Commercial Bank. — [DLD Service Charge Index API](https://gateway.dubailand.gov.ae/servicecharges/detail/propertygroup/1169301573/usage/1/2026)
- Mollak splits the tower into five property groups: main (1094955456), Armani Residences (1167840831), The Residences (1169301573), At the Top (1167843520), Sky Unit/Broadcasting (1167843427). — [Mollak property group lookup](https://gateway.dubailand.gov.ae/lookup/propertygroup/all)
- Approved service charge, AED per sq ft per year, total including unit A/C and reserve fund — [DLD Service Charge Index API](https://gateway.dubailand.gov.ae/servicecharges/detail/propertygroup/1169301573/usage/1/2026):

| Property group / usage | 2025 | 2026 |
|---|---|---|
| The Residences, residential | 55.74 | 58.64 |
| Armani Residences, residential | 61.28 | 66.16 |
| Main group, commercial (corporate suites) | 77.25 | 81.98 |
| Main group, hotel | 41.81 | 42.95 |
| Main group, hospitality | 36.33 | 39.44 |
| Main group, retail | 137.94 | 148.55 |
| Main group, stores | 22.68 | 24.10 |
| At the Top, offices | 363.90 | 381.20 |
| Sky Unit/Broadcasting, offices | 61.31 | 65.74 |

- Property Finder's quoted 2026 figures (55.22 for The Residences, 61.36 for Armani) equal the API totals minus the unit A/C line (3.42 and 4.80). — [Property Finder blog](https://www.propertyfinder.ae/blog/?p=225266) (search snippet)

### Inferences
- "Commercial" in the main Mollak group is the corporate-suite rate: it is the only usage that fits the 33 office units, and the residential groups are separate.
- The gap between 894 and "900" is consistent with merged units: suffix 07 is missing on floor 51 and 06 on floor 72, and both floors have one 366.13 sqm four-bed.
- The published 37 corporate floors do not reconcile with the registry: floors 112-152 hold 32 office units plus 4 "Shop" units (122, 125, 148, 152), 36 registered floors in all, and the 33rd office is on floor 160.

### Gaps
- Makani number: not found.
- The official fact sheet could not be opened; 900 and 144 are not confirmed from an Emaar document.
- Emaar's community name for the building and any owners' committee details were not retrieved (the Mollak board-member API requires a key).
- Service charge years before 2025 are not offered by the API.

## Q4. Existing stacking-plan or 3D inventory tools

### Takeaway
No public interactive 3D or stacking plan of Burj Khalifa with real unit numbers was found. The closest are PropertyIndex's floor-by-floor unit history and floor-plan catalogues on listing portals.

### Cited Findings
- PropertyIndex "PIX Unit History": pick building and floor, see each unit's owner/tenant chain; includes an Airbnb calculator per unit. — [PropertyIndex](https://www.propertyindex.ae/dubai/downtown-dubai-burj-khalifa-area)
- dld-unit-finder: Streamlit app that turns a Property Finder listing URL into candidate DLD unit numbers by matching project, bedrooms and size against the units file. — [GitHub](https://github.com/r6393480-cpu/dld-unit-finder)
- Bayut lists 2D/3D floor plans for the tower ("61 more floor plans"), labelled by position and floor range, e.g. "Unit 17 FLOOR 9-16". — [Bayut floorplans](https://www.bayut.com/floorplans/details-51817.html) (search snippet)
- FAM Properties lists 62 layouts, studio to four-bed, 546-4,983 sq ft. — [FAM Properties](https://famproperties.com/downtown-dubai/burj-khalifa-area/floorplans) (search snippet; page returned 503)

### Inferences
- Bayut's "Unit 17, floors 9-16" label matches the registry's suffix scheme (suffixes 01-18 on floors 9-16), so portal floor plans can be attached to registry units by suffix and floor band.

### Gaps
- Search was limited to two queries on this question; broker-built private tools would not surface.

## Q5. Unit-number format and suffix ranges, from records only

### Takeaway
Unit number = floor number followed by a two-digit position, with no separator and no leading zero: 3 digits on floors 1-9, 4 digits on 10-99, 5 digits from 100 up. In all 1,109 numeric unit numbers the prefix equals the `floor` field.

### Cited Findings
All from [dld_units-open via mirror](https://github.com/r6393480-cpu/dld-unit-finder/releases/download/latest-data/dld_units.db.gz); full list in `units_from_records.json`.

- Examples: 901 (floor 9), 3405 (floor 34), 10803 does not exist, 10707 (floor 107), 13901 (office, floor 139), 16001 (office, floor 160).
- Five non-numeric units: `GRD-T1-057`, `3FR01`, `V1-6 HOTEL`, `V3-BURJ CLUB`, `G01`.
- Tower flats, units per floor and suffix range:

| Floors | Units/floor | Suffixes |
|---|---|---|
| 9-16 | 18 | 01-18 |
| 19 | 22 | 01-22 |
| 20-25 | 23 | 01-23 |
| 26 | 15 | 01-15 |
| 27-33 | 16 | 01-16 |
| 34 | 11 | 01-11 |
| 35-37 | 12 | 01-12 |
| 43 | 9 | 01-09 |
| 44 | 13 | 01-13 |
| 45-50, 52 | 14 | 01-14 |
| 51 | 13 | 01-14 without 07 |
| 53 | 11 | 01-11 |
| 54-63 | 12 | 01-12 |
| 64 | 9 | 01-09 |
| 65-71 | 10 | 01-10 |
| 72 | 9 | 01-10 without 06 |
| 76 | 6 | 01-06 |
| 77 | 8 | 01-08 |
| 78-86 | 9 | 01-09 |
| 87 | 6 | 01-06 |
| 88 | 5 | 01-05 |
| 89-98 | 7 | 01-07 |
| 99-103, 106 | 3 | 01-03 |
| 104-105 | 6 | 01-06 |
| 107 | 2 | 01 and 07 |

- Offices: always suffix 01 (11201 ... 15101, 16001).
- "THE RESIDENCE | Burj Khalifa" (DLD building 2): G01, 101, then x01/x02/x03 on floors 2-12.
- Unit numbers 901-903, 1001-1003, 1101-1103, 1201-1203 exist twice on the plot: once in the tower (building 1, one-bed, 93.95-109.91 sqm) and once in The Residence (building 2, 531-818 sqm). The unique key is `dld_building_number` + `unit`.
- Parking bays are prefixed B1 (831 bays), B2 (724) and CC (362); every unit has at least one bay recorded.
- Largest flat: 10707, five-bed, 1,949.03 sqm (created 2015-03-03). Next: 8706, four-bed, 932.93 sqm.

### Inferences
- Zone labels in `units_from_records.json` ("Armani Residences floors 9-16", "The Residences floors 19-108") are assigned from the published level ranges; DLD records both under the single project "BURJ KHALIFA TOWERS".
- Floors with fewer units than neighbours (26, 34, 43, 53, 64, 76, 87, 88) sit at the bottom of each tier, where the tower steps back or amenity/mechanical space takes part of the plate; the registry does not say which.

### Gaps
- The registry gives no position on the floor plate (wing, orientation, view). Suffix-to-wing mapping must come from floor plans.
- No registered unit on floor 108 despite published "levels 19-108"; whether 10701/10707 are duplexes spanning 107-108 is not stated in the data.
- Floor 160 office (16001, 2,071.64 sqm, created 2024-08-19) is far above the published corporate range; what it physically is was not established.
