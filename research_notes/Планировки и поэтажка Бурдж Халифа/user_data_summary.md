# Burj Khalifa — broker's Drive spreadsheets: data summary

Generated from the Drive folder "All units Just Data". All owner names, phones, e-mails, ID/passport/birth data, nationality and call-log comments were excluded; only a boolean `has_owner_contact` is kept per unit.

## 1. Key finding about the nature of the data

The four "master" workbooks are **not unit registers**. They are exports of Dubai Land Department procedure/transaction records (one row per *party* — seller or buyer — per procedure) for the whole DLD area "Burj Khalifa" (= Downtown Dubai, ~150 buildings), enriched with owner contact data. Only a minority of rows concern the tower itself. Consequently:

- a unit appears only if it had a registered procedure (sale, mortgage, grant, …) in the covered period or appears in the listing files — **585 distinct tower units** were found (544 from transaction sheets + 41 seen only in the listing files), plus 34 records of a separately numbered block of very large low-floor units (see 6.6). The statistic file says the tower has 1080 units, so coverage is roughly half;

- there are **no columns** for view, parking, layout/type code, wing, furnishing or rent in any master workbook — these fields are `null` in `user_units.json`; `rent` is always `[]`;
- bedrooms exist only in the sheet "April To Dec" (column `beds`), so only 94 units have a bedroom count;
- area is given in sq m (column `Size` / `Actual Size`); a few rows of "April To Dec" carry sq ft instead (see 6.2).

## 2. Workbooks, sheet by sheet

### 2.1 `Burj Khalifa (2024) c заметками 23.04.2026.xlsx` (7 MB; Drive holds a byte-identical duplicate, same MD5) — used as base
**Sheet `Full (Before April)`** — 60,719 data rows, dates 2018-02-08 … 2024-03-28, whole Downtown area (156 building names); 1,909 rows belong to the tower.

| Column | Meaning |
|---|---|
| (first column; header cell is a stray date value `11-Feb-1900`) | procedure registration date |
| ProcedureValue | amount of the procedure, AED (sale price, mortgage amount, etc.; 0 for some grants) |
| Master Project | always "Burj Khalifa" (DLD area name) |
| BuildingNameEn | building; tower values: `Burj Khalifa Zone 2B`, `Burj Khalifa Zone 3`, `Burj Khalifa Zone 4`, `Burj Khalifa` (generic), `Armani Residences`, `Burj khalifa Corporate Suites`, `THE RESIDENCE \| Burj Khalifa`, `Burj Khalifa Residences` |
| Size | unit area, sq m |
| UnitNumber | unit number |
| PropertyTypeEn | Flat / Unit / Hotel Apartment / Office / Shop … (tower: Flat, Unit, Office) |
| ProcedurePartyTypeNameEn | Seller / Buyer (role of the person in the row) |
| ProcedureNameEn | procedure type: Sale, Delayed Sell, Complete Delayed Sell, Sell - Pre registration, Mortgage Registration, Modify Mortgage, Grant, Ownership Transfer, Lease Finance Registration, … |
| NameEn, Mobile, CountryNameEn, IdNumber, UaeIdNumber, PassportExpiryDate, BirthDate, UnifiedNumber | PERSONAL — excluded |
| Comment (+3 empty unnamed columns) | broker's call-log notes about the person (no-number / duplicate / call outcome / what the owner said) — PERSONAL, excluded |

**Sheet `April To Dec`** — 3,566 data rows, dates 2024-04-02 … 2024-12-24, whole Downtown; 109 rows belong to the tower. Two row kinds are mixed: rows with a transaction amount and full property attributes (69 tower rows) and rows without amount/property type (40 tower rows; look like owner-lookup records).

| Column | Meaning |
|---|---|
| Date | transaction date |
| Master Location | "Downtown Dubai" / "Burj Khalifa" |
| Master Project, Project, Building 1, BuildingName 2 | project / building labels from two sources; tower rows carry `Burj Khalifa`, `Armani Hotel and Residences` (used here as a generic label for the whole tower, floors 11–86), `BURJ KHALIFA TOWERS`, `Burj Khalifa Zone 2B`, `Burj Khalifa Residences`, `The Residence Burj Khalifa` |
| property_number, UnitNumber | unit number (identical when both present) |
| Completion Status | ready / off-plan |
| Property Type, Sub Type, Usage | Apartments / flat / Residential etc. |
| beds | bedrooms (0 or "studio" = studio) |
| Transaction Amount | AED |
| Actual Size, Built Up, Size | area; sq m when `Size` or `Built Up` is filled; **sq ft when both are empty** (verified: 16 of 26 such values equal 10.764 × the sq m area known for the same unit from other rows) |
| Plot Size | only for plots |
| Municipality No, Municipality Sub No, LandNumber | DM / land identifiers (tower = land 155, DM 345-…); some rows have #N/A or mismatched lookups (102, 119, 211) |
| Owner Name, Phone 1/2, Mobile 1/2, Secondary Mobile | PERSONAL — excluded |

### 2.2 `Burj Khalifa.xlsx` (2.2 MB) — sheet `Sheet1`
18,976 data rows, dates 2023-07-03 … 2023-12-28 (H2 2023 only), whole Downtown; 390 tower rows. Columns: Regis (date), ProcedureValue, AreaNameEn, Project, Plot Pre Reg No, Building No, BuildingNameEn, Size (sq m), UnitNumber, DmNo, DmSubNo, PropertyTypeEn, LandNumber, LandSubNumber, ProcedurePartyTypeNameEn, ProcedureNameEn + personal columns (NameEn, Mobile, CountryNameEn, IdNumber, UaeIdNumber, PassportExpiryDate, BirthDate, UnifiedNumber) + 2 unnamed note columns (22 rows filled).

### 2.3 `Burj Khalifa (с заметками).xlsx` and 2.4 `Burj Khalifa (с заметками) 17.04.26.xlsx` — sheet `Sheet1`
Same structure with one extra empty leading column; 18,209 data rows each (374 tower rows), 292 rows with call-log notes in the two unnamed columns.

### 2.5 `0-50 / 51-100 / 100-150 Burj Khalifa.xlsx` — sheet `Export`
31 / 33 / 30 rows. Columns: Link (portal listing URL — Property Finder or Bayut), Probability (empty in every row), Selection (matched "Building 1 / Unit NNNN"), Area, Land number (155), Building/Villa number (1), Unit number, Project, Status ("Found"), Name / Phone 1 / Phone 2 / Email 1 / Email 2 / Person in charge (PERSONAL — excluded), Date (dd.mm.yyyy; meaning not stated in the file).

### 2.6 `burj khalifa units.xlsx` — sheet `Sheet1`
16 rows, no unit numbers: Building, Bedrooms, Availability, Status (furnishing), View, Size (SQ/FT), Price (text, "N Million"). Copied to `user_stock.json`.

### 2.7 `Burj Khalifa 1 year statistic.xlsx` — sheet `Лист1`
7 type rows + total. Columns: №, Апартамент (type), Количество юнитов в здании (units in building), Продажа (sales in the year, text), % (share of units sold), Аренда (rent deals, text), %.

| № | Type | Units in building | Sales (text as in file) | % | Rent (text as in file) | % |
|---|---|---|---|---|---|---|
| 1 | Studio (546-548 sq ft; до 19-25 этажи) | 28 (3%) | 2 сделки купли-продажи, 40,000 дирх стоимость средняя (точно ошибка) | 0.07 | 11 сделок по аренде, годовой контракт: 135,000 (New) +10% к году / 115,300 (ReNew) +2% к году. Минимальный ценник: 104,500 (548 sq ft, 20 эт - ReNew). 110,000 (546 sq ft, 19 эт - New). Максмиальный ценник: 140,000 (548 sq ft, 21 эт - ReNew); 160,000 (546 sq ft, 21 эт - New). |  |
| 2 | 1 br | 362 (34%) | 38 сделок купли-продажи, 3 млн дирх средняя стоимость недвижимости, 2740 дирх / за квадратный фут | 0.11 | 50 сделок по аренде, годовой контракт: 198,500 (New) +4% к году / 185,000 (ReNew) +9% к году. Минимальный ценник: 148,500 (1096 sq ft, 52 эт - ReNew). 100,000 (1103 sq ft, 22 эт - New). Максмиальный ценник: 300,000 (1182 sq ft, 11 эт - ReNew); 240,000 (1096 sq ft, 72 эт - New). |  |
| 3 | 2 br | 515 (48%) | 74 сделки купли-продажи, 5,61 млн дирх средняя стоимость, 3130 дирх за квадратный фут | 0.14 | 50 сделок по аренде, годовой контракт: 198,500 (New) +4% к году / 185,000 (ReNew) +9% к году. Минимальный ценник: 148,500 (1096 sq ft, 52 эт - ReNew). 100,000 (1103 sq ft, 22 эт - New). Максмиальный ценник: 300,000 (1182 sq ft, 11 эт - ReNew); 240,000 (1096 sq ft, 72 эт - New). |  |
| 4 | 3 br | 109 (10%) | 19 сделок купли-продажи, 8,6 млн дирх средняя стоимость, 3570 дирх за квадратный фут | 0.17 | 34 сделки по аренде, годовой контракт: 500,000 (New) +25% к году / 420,000 (ReNew) +29% к году. Минимальный ценник: 120,000 (2333 sq ft, 30 эт - ReNew). 260,135 (2333 sq ft, 30 эт - New). Максмиальный ценник: 700,000 (2923 sq ft, 91 эт - ReNew); 750,000 (2663 sq ft, 70 эт - New). |  |
| 5 | 4 br | 24 (2%) | 3 сделки купли-продажи, средняя стоимость 20,5 млн дирх, 4010 дирхам за квадратный фут | 0.13 | 9 сделок по аренде, годовой контракт: 479,000 (New) -49% к году / 630,000 (ReNew) +26% к году. Минимальный ценник: 441,000 (4279 sq ft, -- эт - ReNew). 432,000 (4493 sq ft, 99 эт - New - на 48 мес). Максмиальный ценник: 1,000,000 (4279 sq ft, -- эт - ReNew); 850,000 (4493 sq ft, -- эт - New). |  |
| 6 | 5 br | 2 (0,2%) | 1 сделка купли-продажи, средняя цена 56,2 млн дирх, за квадратный фут 2680 дирх | 0.5 |  | 0 |
| 7 | Commercial | 40 (3,7%) | 7 сделок по коммерции, средняя стоимость 45 млн дирхам, за квадратный фут 5300 дирхам | 0.18 | 9 сделок по аренде, годовой контракт: 1,920,000 (New) -36% к году / 200,000 (ReNew) -76% к году. Минимальный ценник: 441,000 (4279 sq ft, -- эт - ReNew). 432,000 (4493 sq ft, 99 эт - New - на 48 мес). Максмиальный ценник: 1,000,000 (4279 sq ft, -- эт - ReNew); 850,000 (4493 sq ft, -- эт - New). |  |
|  |  | 1080 | 144 |  |  |  |
|  | ВЕСЬ РЫНОК В БАШНЕ ЗА 1 ГОД |  | 144 сделки, 5,38 млн дирх средняя стоимость недвижимости, 3030 дирх за квадратный фут, доход от аренды: 5,19% |  |  |  |

## 3. Differences between the four master versions

- `Burj Khalifa.xlsx` → `Burj Khalifa (с заметками).xlsx`: same H2-2023 extract; 767 rows were deleted (18,976 → 18,209; none of the deleted rows has a surviving identical copy), notes were added (22 → 292 rows with notes). For the tower: 390 → 374 rows; 7 party-level transaction records present in the plain file are absent in the notes versions.
- `(с заметками)` → `(с заметками) 17.04.26`: identical data rows in identical order; only the note cells differ (51 rows updated with follow-up call notes).
- `(2024) c заметками 23.04.2026`: a different, much larger extract — 2018-02 … 2024-03 in `Full (Before April)` plus 2024-04 … 2024-12 in `April To Dec`; fewer columns (no Project / DM / land columns in the first sheet). **Every tower transaction record of the three older files is also present in `Full (Before April)`** (0 missing), so the newest file is a superset and was used as base. The older files add only LandNumber=155 / DmNo for the same rows.

## 4. How `user_units.json` was built

- Tower rows selected by building name (list in 2.1) — LandNumber is absent in the main sheet, so the name is the only filter.
- Unit identity = unit number, except that rows labelled `THE RESIDENCE | Burj Khalifa` / `Burj Khalifa Residences` / `The Residence Burj Khalifa` form their own numbering (they collide with Armani Residences numbers 901–1203 but have different areas) and are kept as separate records with `usage = "other_large_units_low_floors"`.
- **Floor / position parsing**: last two digits = position; the leading digits = floor. 3-digit numbers → floor 1–9 (e.g. 904 → floor 9, pos 04); 4-digit → floor 10–99 (3411 → 34 / 11); 5-digit → floor 100+ (10707 → 107 / 07). `G01` → floor 0, pos 01.
- `usage` comes only from the building label: Zone 2B / Zone 3 / Zone 4 → `residential` (zone kept in `raw.zone_label`), `Armani Residences` → `armani_residence`, `Burj khalifa Corporate Suites` → `corporate_suite`; `null` when the unit only ever appears under the generic labels `Burj Khalifa` / `Armani Hotel and Residences` or only in listing files. No usage was inferred from the floor number.
- `bedrooms` only from `beds` of sheet `April To Dec`; `type_label` derived from it (or "Office" from PropertyTypeEn).
- Area: sq m is the original unit (`area_original_unit`), sq ft = sq m × 10.7639; for 10 units only a sq ft value exists (original unit sq ft, converted to sq m).
- `transactions`: one entry per distinct (date, procedure type, amount) after merging seller/buyer party rows and the four files; `amount_aed` is the procedure value (for mortgages it is the mortgage amount, not a price). Entries from `April To Dec` have `type = null` (the sheet has no procedure-type column). The 40 `April To Dec` rows without an amount are listed in `raw.april_to_dec_rows_without_amount` and are not counted as transactions.
- `note_dropped = true` where a substantive call-log note existed on any row of the unit (all notes are about owners/calls, so all were dropped; `property_notes` is always null).
- `listing_count` = number of rows in the three listing files matched to the unit.

## 5. Counts

- Records in `user_units.json`: **619** = 585 tower units + 34 low-floor large-unit records.
- Transactions kept: 868 (date range 2018-02-08 … 2024-12-24).
- Units with owner contact data present in source: 584; with a dropped note: 61.
- `user_listings.json`: 92 rows kept (89 distinct units), 2 excluded.
- `user_stock.json`: 16 rows.

### 5.1 By usage label

| usage | units |
|---|---|
| residential | 364 |
| None | 139 |
| armani_residence | 72 |
| other_large_units_low_floors | 34 |
| corporate_suite | 10 |

### 5.2 By bedroom type vs the "1 year statistic" file

| Type | Statistic file (units in building) | Units with this type in the spreadsheets |
|---|---|---|
| Studio | 28 | 2 |
| 1 BR | 362 | 29 |
| 2 BR | 515 | 52 |
| 3 BR | 109 | 9 |
| 4 BR | 24 | 0 |
| 5 BR | 2 | 0 |
| Commercial | 40 | 10 (corporate-suite / office records) |
| Total | 1080 | 102 typed; 585 tower units known in total; 483 without any type |

The spreadsheets cannot reproduce the 28/362/515/109/24/2/40 split: a bedroom count exists only for units that traded in Apr–Dec 2024. (The 4-BR record `G01` belongs to the separate low-floor block and is not in the table.)

## 6. Per-floor table (tower units; observed units only — a lower bound of the real count)

| Floor | Units found | Max position | Positions found | Labels |
|---|---|---|---|---|
| 9 | 12 | 18 | 01, 02, 03, 04, 05, 07, 10, 11, 13, 14, 16, 18 | armani_residence:12 |
| 10 | 12 | 18 | 01, 02, 04, 06, 07, 08, 10, 12, 13, 15, 17, 18 | armani_residence:10, unlabelled:2 |
| 11 | 9 | 18 | 02, 03, 05, 09, 11, 14, 15, 17, 18 | armani_residence:8, unlabelled:1 |
| 12 | 10 | 17 | 01, 02, 03, 06, 08, 10, 11, 12, 13, 17 | armani_residence:8, unlabelled:2 |
| 13 | 12 | 17 | 01, 03, 04, 08, 09, 10, 11, 12, 13, 14, 16, 17 | armani_residence:10, unlabelled:2 |
| 14 | 11 | 18 | 03, 04, 05, 08, 09, 10, 12, 13, 16, 17, 18 | armani_residence:7, unlabelled:4 |
| 15 | 11 | 18 | 01, 02, 03, 05, 07, 10, 13, 14, 15, 17, 18 | armani_residence:10, unlabelled:1 |
| 16 | 10 | 17 | 01, 02, 03, 07, 09, 10, 12, 14, 15, 17 | armani_residence:7, unlabelled:3 |
| 19 | 11 | 21 | 02, 03, 06, 10, 11, 12, 13, 15, 17, 18, 21 | Zone 2B:9, unlabelled:2 |
| 20 | 11 | 23 | 01, 02, 04, 05, 06, 07, 08, 12, 16, 19, 23 | Zone 2B:6, unlabelled:5 |
| 21 | 11 | 23 | 02, 06, 09, 10, 11, 16, 17, 19, 21, 22, 23 | Zone 2B:6, unlabelled:5 |
| 22 | 12 | 22 | 04, 06, 07, 08, 10, 11, 13, 14, 15, 16, 17, 22 | Zone 2B:9, unlabelled:3 |
| 23 | 10 | 23 | 01, 06, 07, 08, 09, 13, 18, 20, 22, 23 | Zone 2B:10 |
| 24 | 9 | 23 | 02, 09, 10, 12, 15, 20, 21, 22, 23 | Zone 2B:6, unlabelled:3 |
| 25 | 13 | 23 | 01, 02, 04, 05, 07, 09, 11, 12, 14, 17, 19, 21, 23 | Zone 2B:8, unlabelled:5 |
| 26 | 7 | 11 | 01, 02, 03, 04, 05, 10, 11 | Zone 2B:4, unlabelled:3 |
| 27 | 11 | 16 | 03, 04, 05, 06, 07, 09, 10, 11, 13, 14, 16 | Zone 2B:8, unlabelled:3 |
| 28 | 9 | 16 | 01, 04, 05, 07, 08, 12, 13, 15, 16 | Zone 2B:5, unlabelled:4 |
| 29 | 11 | 16 | 02, 03, 04, 06, 07, 09, 11, 12, 13, 14, 16 | Zone 2B:10, unlabelled:1 |
| 30 | 9 | 16 | 03, 04, 07, 08, 09, 12, 13, 15, 16 | Zone 2B:8, unlabelled:1 |
| 31 | 5 | 14 | 03, 04, 09, 12, 14 | Zone 2B:4, unlabelled:1 |
| 32 | 10 | 14 | 01, 02, 03, 04, 05, 06, 09, 12, 13, 14 | Zone 2B:7, unlabelled:3 |
| 33 | 10 | 15 | 01, 03, 04, 07, 08, 11, 12, 13, 14, 15 | Zone 2B:8, unlabelled:2 |
| 34 | 6 | 11 | 01, 04, 07, 08, 10, 11 | Zone 2B:5, unlabelled:1 |
| 35 | 4 | 10 | 04, 05, 08, 10 | Zone 2B:4 |
| 36 | 7 | 12 | 02, 04, 05, 06, 10, 11, 12 | Zone 2B:6, unlabelled:1 |
| 37 | 5 | 06 | 02, 03, 04, 05, 06 | Zone 2B:3, unlabelled:2 |
| 43 | 2 | 09 | 06, 09 | unlabelled:1, Zone 3:1 |
| 44 | 5 | 12 | 01, 02, 08, 10, 12 | Zone 3:3, unlabelled:2 |
| 45 | 8 | 14 | 01, 04, 05, 07, 08, 09, 11, 14 | Zone 3:4, unlabelled:4 |
| 46 | 3 | 10 | 05, 06, 10 | Zone 3:2, unlabelled:1 |
| 47 | 8 | 14 | 03, 04, 05, 07, 09, 10, 12, 14 | Zone 3:6, unlabelled:2 |
| 48 | 5 | 14 | 06, 07, 08, 10, 14 | Zone 3:4, unlabelled:1 |
| 49 | 7 | 13 | 01, 02, 03, 04, 10, 12, 13 | Zone 3:6, unlabelled:1 |
| 50 | 7 | 13 | 04, 05, 06, 07, 09, 11, 13 | Zone 3:6, unlabelled:1 |
| 51 | 13 | 14 | 01, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14 | Zone 3:13 |
| 52 | 5 | 10 | 03, 04, 05, 09, 10 | Zone 3:4, unlabelled:1 |
| 53 | 5 | 11 | 01, 04, 06, 10, 11 | Zone 3:5 |
| 54 | 4 | 09 | 06, 07, 08, 09 | Zone 3:3, unlabelled:1 |
| 55 | 6 | 12 | 02, 03, 04, 06, 11, 12 | Zone 3:6 |
| 56 | 8 | 12 | 02, 03, 06, 07, 08, 09, 10, 12 | Zone 3:8 |
| 57 | 6 | 10 | 02, 03, 04, 07, 08, 10 | Zone 3:4, unlabelled:2 |
| 58 | 7 | 12 | 01, 03, 05, 07, 09, 11, 12 | unlabelled:4, Zone 3:3 |
| 59 | 10 | 12 | 02, 03, 04, 05, 06, 08, 09, 10, 11, 12 | Zone 3:7, unlabelled:3 |
| 60 | 7 | 12 | 01, 04, 06, 07, 08, 11, 12 | Zone 3:6, unlabelled:1 |
| 61 | 5 | 12 | 01, 04, 06, 09, 12 | unlabelled:3, Zone 3:2 |
| 62 | 11 | 12 | 01, 02, 03, 04, 05, 06, 08, 09, 10, 11, 12 | Zone 3:11 |
| 63 | 9 | 12 | 02, 04, 05, 06, 07, 09, 10, 11, 12 | Zone 3:7, unlabelled:2 |
| 64 | 5 | 09 | 01, 04, 06, 07, 09 | Zone 3:5 |
| 65 | 5 | 08 | 01, 03, 05, 07, 08 | unlabelled:3, Zone 3:2 |
| 66 | 4 | 10 | 01, 05, 07, 10 | unlabelled:2, Zone 3:2 |
| 67 | 5 | 10 | 01, 04, 07, 09, 10 | Zone 3:3, unlabelled:2 |
| 68 | 4 | 07 | 02, 03, 06, 07 | Zone 3:3, unlabelled:1 |
| 69 | 3 | 09 | 06, 07, 09 | Zone 3:2, unlabelled:1 |
| 70 | 2 | 08 | 04, 08 | Zone 3:1, unlabelled:1 |
| 71 | 10 | 10 | 01, 02, 03, 04, 05, 06, 07, 08, 09, 10 | unlabelled:10 |
| 72 | 8 | 10 | 02, 03, 04, 05, 06, 07, 08, 10 | Zone 3:5, unlabelled:3 |
| 76 | 1 | 03 | 03 | unlabelled:1 |
| 77 | 5 | 06 | 02, 03, 04, 05, 06 | unlabelled:3, Zone 4:2 |
| 78 | 6 | 09 | 01, 03, 05, 06, 07, 09 | Zone 4:3, unlabelled:3 |
| 79 | 5 | 09 | 03, 04, 07, 08, 09 | Zone 4:4, unlabelled:1 |
| 80 | 7 | 09 | 01, 02, 03, 05, 06, 08, 09 | Zone 4:6, unlabelled:1 |
| 81 | 3 | 08 | 01, 05, 08 | unlabelled:2, Zone 4:1 |
| 82 | 7 | 09 | 02, 03, 04, 05, 06, 07, 09 | Zone 4:6, unlabelled:1 |
| 83 | 6 | 09 | 01, 02, 03, 04, 07, 09 | unlabelled:4, Zone 4:2 |
| 84 | 6 | 08 | 01, 02, 05, 06, 07, 08 | Zone 4:5, unlabelled:1 |
| 85 | 3 | 08 | 01, 03, 08 | Zone 4:2, unlabelled:1 |
| 86 | 6 | 07 | 01, 02, 03, 05, 06, 07 | Zone 4:4, unlabelled:2 |
| 87 | 4 | 06 | 01, 02, 03, 06 | Zone 4:3, unlabelled:1 |
| 88 | 6 | 07 | 01, 02, 03, 05, 06, 07 | Zone 4:6 |
| 89 | 5 | 06 | 01, 03, 04, 05, 06 | Zone 4:4, unlabelled:1 |
| 90 | 3 | 04 | 01, 02, 04 | Zone 4:3 |
| 91 | 5 | 07 | 02, 04, 05, 06, 07 | Zone 4:5 |
| 92 | 1 | 06 | 06 | unlabelled:1 |
| 93 | 4 | 06 | 01, 02, 05, 06 | Zone 4:4 |
| 94 | 3 | 06 | 04, 05, 06 | Zone 4:3 |
| 95 | 7 | 07 | 01, 02, 03, 04, 05, 06, 07 | Zone 4:7 |
| 96 | 3 | 06 | 01, 02, 06 | Zone 4:3 |
| 98 | 6 | 07 | 01, 02, 04, 05, 06, 07 | Zone 4:6 |
| 99 | 1 | 01 | 01 | Zone 4:1 |
| 101 | 1 | 03 | 03 | Zone 4:1 |
| 102 | 3 | 03 | 01, 02, 03 | Zone 4:3 |
| 103 | 2 | 03 | 02, 03 | Zone 4:2 |
| 104 | 6 | 06 | 01, 02, 03, 04, 05, 06 | Zone 4:6 |
| 105 | 6 | 06 | 01, 02, 03, 04, 05, 06 | Zone 4:6 |
| 106 | 2 | 02 | 01, 02 | Zone 4:2 |
| 107 | 4 | 07 | 01, 02, 06, 07 | Zone 4:4 |
| 112 | 1 | 01 | 01 | corporate_suite:1 |
| 114 | 1 | 01 | 01 | corporate_suite:1 |
| 115 | 1 | 01 | 01 | corporate_suite:1 |
| 116 | 1 | 01 | 01 | corporate_suite:1 |
| 127 | 1 | 01 | 01 | corporate_suite:1 |
| 130 | 1 | 01 | 01 | unlabelled:1 |
| 131 | 1 | 01 | 01 | unlabelled:1 |
| 134 | 1 | 01 | 01 | corporate_suite:1 |
| 142 | 1 | 01 | 01 | corporate_suite:1 |
| 143 | 1 | 01 | 01 | unlabelled:1 |
| 144 | 1 | 01 | 01 | corporate_suite:1 |
| 145 | 1 | 01 | 01 | corporate_suite:1 |
| 146 | 1 | 01 | 01 | corporate_suite:1 |

### 6.1 Floors with no units in the data (1–146)

1, 2, 3, 4, 5, 6, 7, 8, 17, 18, 38, 39, 40, 41, 42, 73, 74, 75, 97, 100, 108, 109, 110, 111, 113, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 128, 129, 132, 133, 135, 136, 137, 138, 139, 140, 141

Floors 1–8 appear only in the separate low-floor block (6.6). Floors with tower units: 9, 10, 11, 12, 13, 14, 15, 16, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 98, 99, 101, 102, 103, 104, 105, 106, 107, 112, 114, 115, 116, 127, 130, 131, 134, 142, 143, 144, 145, 146.

### 6.2 Per-zone picture (max position seen per floor)

| Zone (as labelled in the data) | Floors with data | Units found | Max position per floor (floor:max) |
|---|---|---|---|
| Armani Residences (floors 9–16) | 8 | 87 | 9:18, 10:18, 11:18, 12:17, 13:17, 14:18, 15:18, 16:17 |
| Zone 2B label (floors 19–37) | 19 | 171 | 19:21, 20:23, 21:23, 22:22, 23:23, 24:23, 25:23, 26:11, 27:16, 28:16, 29:16, 30:16, 31:14, 32:14, 33:15, 34:11, 35:10, 36:12, 37:06 |
| Zone 3 label (floors 43–72) | 30 | 187 | 43:09, 44:12, 45:14, 46:10, 47:14, 48:14, 49:13, 50:13, 51:14, 52:10, 53:11, 54:09, 55:12, 56:12, 57:10, 58:12, 59:12, 60:12, 61:12, 62:12, 63:12, 64:09, 65:08, 66:10, 67:10, 68:07, 69:09, 70:08, 71:10, 72:10 |
| Zone 4 label (floors 77–108) | 29 | 126 | 77:06, 78:09, 79:09, 80:09, 81:08, 82:09, 83:09, 84:08, 85:08, 86:07, 87:06, 88:07, 89:06, 90:04, 91:07, 92:06, 93:06, 94:06, 95:07, 96:06, 98:07, 99:01, 101:03, 102:03, 103:03, 104:06, 105:06, 106:02, 107:07 |
| Corporate Suites label (floors 112–154) | 13 | 13 | 112:01, 114:01, 115:01, 116:01, 127:01, 130:01, 131:01, 134:01, 142:01, 143:01, 144:01, 145:01, 146:01 |

Max position is the best available indicator of units per floor, but it is still only a lower bound (the highest-numbered unit of a floor may never have traded).

### 6.3 Area stacks (same position, same area on successive floors that have data)

A stack = run of floors (in ascending order of floors for which this position has an area) with an identical area. Floors where the position has no data are skipped, not treated as a break; `floors with data` shows how many floors of the range are actually observed.

| Position | Floor range | Floors with data | Area sq m | Area sq ft | Bedrooms (where known) | Labels |
|---|---|---|---|---|---|---|
| 01 | 9–16 | 6 (9, 10, 12, 13, 15, 16) | 97.47 | 1049.2 | 1 | armani_residence, unlabelled |
| 01 | 20–25 | 3 (20, 23, 25) | 102.47 | 1103.0 | 1 | Zone 2B, unlabelled |
| 01 | 26–34 | 5 (26, 28, 32, 33, 34) | 152.27 | 1639.0 | 2 | Zone 2B, unlabelled |
| 01 | 44–62 | 9 (44, 45, 49, 51, 53, 58, 60, 61, 62) | 132.67 | 1428.0 | 2 | Zone 3, unlabelled |
| 01 | 65–71 | 4 (65, 66, 67, 71) | 178.93 | 1926.0 | 2 | Zone 3, unlabelled |
| 01 | 78–98 | 13 (78, 80, 81, 83, 86, 87, 88, 89, 90, 93, 95, 96, 98) | 105.26 | 1133.0 | 1 | Zone 4, unlabelled |
| 01 | 104–105 | 2 (104, 105) | 195.84 | 2108.0 | — | Zone 4 |
| 01 | 114–115 | 2 (114, 115) | 1039.32 | 11187.1 | — | corporate_suite |
| 01 | 130–134 | 3 (130, 131, 134) | 818.17 | 8806.7 | — | corporate_suite, unlabelled |
| 01 | 142–143 | 2 (142, 143) | 583.98 | 6285.9 | — | corporate_suite, unlabelled |
| 01 | 145–146 | 2 (145, 146) | 499.33 | 5374.7 | — | corporate_suite |
| 02 | 9–16 | 6 (9, 10, 11, 12, 15, 16) | 93.95 | 1011.3 | — | armani_residence, unlabelled |
| 02 | 19–25 | 4 (19, 21, 24, 25) | 50.73 | 546.1 | 0 | Zone 2B, unlabelled |
| 02 | 26–37 | 5 (26, 29, 32, 36, 37) | 186.55 | 2008.0 | 2 | Zone 2B, unlabelled |
| 02 | 44–63 | 8 (44, 49, 55, 56, 57, 59, 62, 63) | 165.18 | 1778.0 | 2 | Zone 3 |
| 02 | 68–72 | 3 (68, 71, 72) | 177.35 | 1909.0 | 2 | Zone 3, unlabelled |
| 02 | 77–98 | 14 (77, 80, 82, 83, 84, 86, 87, 88, 90, 91, 93, 95, 96, 98) | 189.15 | 2036.0 | 2 | Zone 4 |
| 02 | 102–103 | 2 (102, 103) | 426.98 | 4596.0 | — | Zone 4 |
| 02 | 104–105 | 2 (104, 105) | 195.84 | 2108.0 | 2 | Zone 4 |
| 03 | 9–16 | 7 (9, 11, 12, 13, 14, 15, 16) | 109.91 | 1183.1 | — | armani_residence |
| 03 | 26–37 | 8 (26, 27, 29, 30, 31, 32, 33, 37) | 216.74 | 2333.0 | 3 | Zone 2B, unlabelled |
| 03 | 47–62 | 9 (47, 49, 51, 55, 56, 57, 58, 59, 62) | 165.18 | 1778.0 | 2 | Zone 3, unlabelled |
| 03 | 65–72 | 4 (65, 68, 71, 72) | 189.34 | 2038.0 | — | Zone 3, unlabelled |
| 03 | 76–77 | 2 (76, 77) | 189.15 | 2036.0 | 2 | unlabelled |
| 03 | 78–86 | 7 (78, 79, 80, 82, 83, 85, 86) | 191.19 | 2058.0 | 2 | Zone 4, unlabelled |
| 03 | 87–95 | 4 (87, 88, 89, 95) | 247.4 | 2663.0 | 3 | Zone 4, unlabelled |
| 03 | 101–103 | 3 (101, 102, 103) | 417.41 | 4493.0 | — | Zone 4 |
| 03 | 104–105 | 2 (104, 105) | 219.07 | 2358.0 | — | Zone 4 |
| 04 | 9–14 | 4 (9, 10, 13, 14) | 201.98 | 2174.1 | — | armani_residence, unlabelled |
| 04 | 20–25 | 3 (20, 22, 25) | 216.74 | 2333.0 | — | Zone 2B |
| 04 | 26–37 | 10 (26, 27, 29, 31, 32, 33, 34, 35, 36, 37) | 152.27 | 1639.0 | 2 | Zone 2B, unlabelled |
| 04 | 45–63 | 13 (45, 47, 49, 50, 51, 52, 53, 55, 59, 60, 61, 62, 63) | 101.82 | 1096.0 | — | Zone 3, unlabelled |
| 04 | 67–71 | 3 (67, 70, 71) | 101.82 | 1096.0 | 1 | Zone 3, unlabelled |
| 04 | 79–83 | 3 (79, 82, 83) | 105.26 | 1133.0 | 1 | Zone 4, unlabelled |
| 04 | 89–98 | 6 (89, 90, 91, 94, 95, 98) | 271.56 | 2923.0 | — | Zone 4 |
| 04 | 104–105 | 2 (104, 105) | 206.06 | 2218.0 | — | Zone 4 |
| 05 | 9–15 | 4 (9, 11, 14, 15) | 109.83 | 1182.2 | 1 | armani_residence, unlabelled |
| 05 | 20–25 | 2 (20, 25) | 50.73 | 546.1 | — | Zone 2B |
| 05 | 27–37 | 5 (27, 28, 32, 35, 37) | 152.27 | 1639.0 | 2 | Zone 2B, unlabelled |
| 05 | 46–63 | 8 (46, 47, 50, 51, 52, 59, 62, 63) | 128.02 | 1378.0 | 1 | Zone 3, unlabelled |
| 05 | 66–72 | 3 (66, 71, 72) | 175.4 | 1888.0 | — | Zone 3, unlabelled |
| 05 | 78–80 | 2 (78, 80) | 195.93 | 2109.0 | — | Zone 4 |
| 05 | 81–86 | 4 (81, 82, 84, 86) | 221.85 | 2388.0 | 2 | Zone 4 |
| 05 | 88–98 | 7 (88, 89, 91, 93, 94, 95, 98) | 253.44 | 2728.0 | — | Zone 4 |
| 05 | 104–105 | 2 (104, 105) | 195.84 | 2108.0 | — | Zone 4 |
| 06 | 10–12 | 2 (10, 12) | 178.96 | 1926.3 | 2 | armani_residence, unlabelled |
| 06 | 20–23 | 4 (20, 21, 22, 23) | 102.47 | 1103.0 | 1 | Zone 2B, unlabelled |
| 06 | 27–37 | 5 (27, 29, 32, 36, 37) | 216.74 | 2333.0 | 3 | Zone 2B, unlabelled |
| 06 | 46–63 | 12 (46, 48, 50, 51, 53, 54, 55, 56, 60, 61, 62, 63) | 101.82 | 1096.0 | 1 | Zone 3, unlabelled |
| 06 | 68–72 | 4 (68, 69, 71, 72) | 190.73 | 2053.0 | 2 | Zone 3, unlabelled |
| 06 | 78–86 | 5 (78, 80, 82, 84, 86) | 253.44 | 2728.0 | 3 | Zone 4, unlabelled |
| 06 | 88–98 | 9 (88, 89, 91, 92, 93, 94, 95, 96, 98) | 188.87 | 2033.0 | 2 | Zone 4, unlabelled |
| 06 | 104–107 | 3 (104, 105, 107) | 213.49 | 2298.0 | — | Zone 4 |
| 07 | 9–16 | 4 (9, 10, 15, 16) | 178.97 | 1926.4 | — | armani_residence |
| 07 | 20–23 | 3 (20, 22, 23) | 102.47 | 1103.0 | — | Zone 2B, unlabelled |
| 07 | 27–34 | 6 (27, 28, 29, 30, 33, 34) | 186.55 | 2008.0 | 2 | Zone 2B |
| 07 | 45–63 | 10 (45, 47, 48, 50, 51, 54, 56, 57, 60, 63) | 175.4 | 1888.0 | 2 | Zone 3, unlabelled |
| 07 | 65–72 | 5 (65, 68, 69, 71, 72) | 191.01 | 2056.0 | 2 | Zone 3, unlabelled |
| 07 | 78–86 | 6 (78, 79, 82, 83, 84, 86) | 204.67 | 2203.0 | 2 | Zone 4, unlabelled |
| 07 | 88–98 | 4 (88, 91, 95, 98) | 173.54 | 1868.0 | — | Zone 4 |
| 08 | 10–14 | 4 (10, 12, 13, 14) | 109.72 | 1181.0 | 1 | armani_residence, unlabelled |
| 08 | 20–23 | 3 (20, 22, 23) | 50.73 | 546.1 | — | Zone 2B |
| 08 | 28–35 | 5 (28, 30, 33, 34, 35) | 152.27 | 1639.0 | 2 | Zone 2B |
| 08 | 48–62 | 8 (48, 51, 54, 56, 57, 59, 60, 62) | 190.73 | 2053.0 | 2 | Zone 3, unlabelled |
| 08 | 65–72 | 4 (65, 70, 71, 72) | 247.4 | 2663.0 | 3 | Zone 3, unlabelled |
| 08 | 79–85 | 5 (79, 80, 81, 84, 85) | 177.35 | 1909.0 | 2 | Zone 4, unlabelled |
| 09 | 11–16 | 4 (11, 13, 14, 16) | 201.82 | 2172.4 | 2 | unlabelled |
| 09 | 21–24 | 3 (21, 23, 24) | 50.91 | 548.0 | 0 | Zone 2B, unlabelled |
| 09 | 27–32 | 4 (27, 29, 30, 32) | 102.47 | 1103.0 | — | Zone 2B, unlabelled |
| 09 | 45–63 | 9 (45, 47, 50, 51, 52, 56, 58, 62, 63) | 191.01 | 2056.0 | 2 | Zone 3, unlabelled |
| 09 | 67–71 | 3 (67, 69, 71) | 175.4 | 1888.0 | 2 | Zone 3, unlabelled |
| 09 | 79–83 | 4 (79, 80, 82, 83) | 182.83 | 1968.0 | — | Zone 4, unlabelled |
| 10 | 9–16 | 7 (9, 10, 12, 13, 14, 15, 16) | 110.08 | 1184.9 | 1 | armani_residence |
| 10 | 22–24 | 2 (22, 24) | 91.6 | 986.0 | 1 | Zone 2B, unlabelled |
| 10 | 35–36 | 2 (35, 36) | 186.55 | 2008.0 | — | Zone 2B |
| 10 | 46–52 | 5 (46, 48, 49, 51, 52) | 108.98 | 1173.1 | 1 | Zone 3 |
| 10 | 56–63 | 5 (56, 57, 59, 62, 63) | 247.4 | 2663.0 | — | Zone 3, unlabelled |
| 10 | 66–71 | 2 (66, 71) | 159.42 | 1716.0 | — | Zone 3, unlabelled |
| 11 | 9–13 | 4 (9, 11, 12, 13) | 191.18 | 2057.8 | — | armani_residence |
| 11 | 19–26 | 5 (19, 21, 22, 25, 26) | 143.63 | 1546.0 | 2 | Zone 2B, unlabelled |
| 11 | 27–29 | 2 (27, 29) | 76.74 | 826.0 | 1 | Zone 2B |
| 11 | 45–51 | 3 (45, 50, 51) | 215.81 | 2323.0 | — | Zone 3, unlabelled |
| 11 | 55–63 | 6 (55, 58, 59, 60, 62, 63) | 175.4 | 1888.0 | 2 | Zone 3 |
| 12 | 10–16 | 5 (10, 12, 13, 14, 16) | 178.97 | 1926.4 | — | armani_residence |
| 12 | 20–33 | 9 (20, 24, 25, 28, 29, 30, 31, 32, 33) | 143.63 | 1546.0 | 2 | Zone 2B, unlabelled |
| 12 | 47–51 | 3 (47, 49, 51) | 165.18 | 1778.0 | 2 | Zone 3, unlabelled |
| 12 | 55–63 | 7 (55, 56, 59, 60, 61, 62, 63) | 159.42 | 1716.0 | — | Zone 3, unlabelled |
| 13 | 9–15 | 6 (9, 10, 12, 13, 14, 15) | 109.96 | 1183.6 | — | armani_residence |
| 13 | 22–23 | 2 (22, 23) | 76.74 | 826.0 | — | Zone 2B |
| 13 | 27–33 | 6 (27, 28, 29, 30, 32, 33) | 143.63 | 1546.0 | 2 | Zone 2B, unlabelled |
| 13 | 49–51 | 3 (49, 50, 51) | 89.93 | 968.0 | 1 | Zone 3, unlabelled |
| 14 | 9–16 | 5 (9, 11, 13, 15, 16) | 97.6 | 1050.6 | — | armani_residence |
| 14 | 22–25 | 2 (22, 25) | 86.96 | 936.0 | 1 | Zone 2B, unlabelled |
| 14 | 27–33 | 5 (27, 29, 31, 32, 33) | 91.6 | 986.0 | — | Zone 2B |
| 14 | 47–51 | 3 (47, 48, 51) | 159.42 | 1716.0 | — | Zone 3 |
| 15 | 10–16 | 4 (10, 11, 15, 16) | 97.6 | 1050.6 | 1 | armani_residence |
| 15 | 19–22 | 2 (19, 22) | 102.47 | 1103.0 | 1 | Zone 2B |
| 15 | 30–33 | 2 (30, 33) | 102.01 | 1098.0 | — | Zone 2B |
| 16 | 9–13 | 2 (9, 13) | 110.06 | 1184.7 | — | armani_residence |
| 16 | 21–30 | 6 (21, 22, 27, 28, 29, 30) | 102.47 | 1103.0 | 1 | Zone 2B, unlabelled |
| 17 | 10–14 | 5 (10, 11, 12, 13, 14) | 91.57 | 985.7 | 1 | armani_residence, unlabelled |
| 17 | 21–25 | 3 (21, 22, 25) | 86.96 | 936.0 | — | Zone 2B, unlabelled |
| 18 | 9–15 | 5 (9, 10, 11, 14, 15) | 97.02 | 1044.3 | — | armani_residence |
| 19 | 20–25 | 3 (20, 21, 25) | 143.63 | 1546.0 | 2 | Zone 2B |
| 20 | 23–24 | 2 (23, 24) | 143.63 | 1546.0 | — | Zone 2B |
| 21 | 21–25 | 3 (21, 24, 25) | 91.6 | 986.0 | — | Zone 2B |
| 22 | 22–24 | 3 (22, 23, 24) | 102.01 | 1098.0 | 1 | Zone 2B, unlabelled |
| 23 | 21–25 | 4 (21, 23, 24, 25) | 102.47 | 1103.0 | 1 | Zone 2B |

108 stacks of ≥2 floors; 41 unit areas do not repeat on a neighbouring observed floor.

### 6.4 Most frequent areas (sq m → units)

101.82 (28), 143.63 (27), 152.27 (27), 102.47 (26), 175.4 (23), 165.18 (20), 216.74 (17), 189.15 (16), 105.26 (16), 191.01 (15), 247.4 (15), 159.42 (14), 186.55 (13), 190.73 (12), 253.44 (12), 91.6 (10), 178.97 (9), 97.6 (9), 50.73 (9), 132.67 (9), 188.87 (9), 76.74 (8), 128.02 (8), 177.35 (8), 195.84 (8), 109.91 (7), 110.08 (7), 86.96 (7), 191.19 (7), 97.47 (6), 93.95 (6), 109.96 (6), 102.01 (6), 204.67 (6), 271.56 (6), 97.02 (5), 91.57 (5), 215.81 (5), 108.98 (5), 201.98 (4). Distinct areas: 78.

### 6.5 Listing files

92 rows kept; duplicates across/within files (same unit listed more than once): 2704×2, 5205×2, 5906×2. 41 listed units have no record in the transaction sheets (added to `user_units.json` with nulls, `raw.seen_only_in_listing_files`): 1416, 1517, 1617, 1906, 2002, 2016, 2023, 2110, 2122, 2415, 2507, 2509, 2605, 2804, 2815, 3004, 3109, 3311, 3605, 4505, 4508, 4514, 4710, 5203, 5409, 5704, 5805, 5807, 5812, 5906, 5909, 6109, 6505, 6607, 6707, 6710, 7204, 7210, 7809, 8401, 8501.

Excluded rows: 0-50 Burj Khalifa.xlsx row 23: unit T0103, project "Burj Khalifa Area", area "Trade Center Second", land 22 — not the tower; 51-100 Burj Khalifa.xlsx row 33: unit T0103, project "Burj Khalifa Area", area "Trade Center Second", land 22 — not the tower.

### 6.6 Separate low-floor block (`THE RESIDENCE | Burj Khalifa` / `Burj Khalifa Residences` / `The Residence Burj Khalifa`)

Units numbered G01, 101, 201–203 … 1201–1203 (three per floor, floors 1–12) with areas ≈ 764.6 / 819.6 / 532.8 sq m (101: 1,477.9; 202: 822.6; G01: 718.7 sq m, 4 beds). They share unit numbers with Armani Residences 901–1203 but have different areas, so they are a different set of properties. The spreadsheets do not say what they are (they are too large and too regular to be ordinary apartments); kept as-is, not interpreted.

| Unit | Area sq m | Transactions |
|---|---|---|
| G01 | 718.73 | 1 |
| 101 | 1477.88 | 1 |
| 201 | 764.44 | 1 |
| 202 | 822.55 | 1 |
| 203 | 532.77 | 1 |
| 301 | 764.63 | 1 |
| 302 | 819.6 | 1 |
| 303 | 532.77 | 1 |
| 401 | 764.63 | 1 |
| 402 | 819.6 | 1 |
| 501 | 764.63 | 1 |
| 502 | 819.6 | 1 |
| 503 | 532.77 | 1 |
| 601 | 764.63 | 1 |
| 602 | 819.6 | 1 |
| 603 | 532.77 | 1 |
| 701 | 764.63 | 2 |
| 702 | 819.6 | 1 |
| 703 | 532.77 | 1 |
| 801 | 764.63 | 1 |
| 802 | 819.6 | 1 |
| 803 | 532.77 | 1 |
| 901 | 764.63 | 1 |
| 902 | 819.6 | 1 |
| 903 | 532.77 | 1 |
| 1001 | 764.63 | 1 |
| 1002 | 819.6 | 1 |
| 1003 | 532.77 | 2 |
| 1101 | 764.63 | 1 |
| 1102 | 819.6 | 1 |
| 1103 | 532.77 | 1 |
| 1201 | 764.63 | 1 |
| 1202 | 819.6 | 1 |
| 1203 | 532.77 | 1 |

## 7. Data-quality problems

1. **Coverage**: only 585 of ~1080 tower units are present; any per-floor count is a lower bound.
2. **Units on floors usually published as mechanical (17–18, 40–42, 73–75, 109–111, 136–138)**: none. Units on floors 38–39 / 76 / 122–125: 7603. (The mechanical-floor list is general public knowledge about the tower, not from the spreadsheets.)
3. **Floor 13 exists** in the numbering (12 units, e.g. 1301, 1303, 1304, 1308) — no floor is skipped in unit numbers.
4. **Mixed area units**: 26 units have rows in `April To Dec` whose area is in sq ft (503, 1006, 1008, 1217, 2109, 2511, 2807, 2812, 2907, 2911, 3213, 3411, 3604, 3702, 4806, 6006, 6202, 6704, 7904, 7908, 8101, 8601, 8803, 9206, 13001, 13101); for 10 of them (1008, 2511, 2812, 3213, 3702, 4806, 7908, 8101, 8601, 9206) no sq m value exists elsewhere, so the sq ft value was converted (rule in 2.1; not cross-checkable for these).
5. **Unit-number collisions** between Armani Residences and the low-floor block (901–903, 1001–1003, 1101–1103, 1201–1203) — resolved by building label, see 6.6. A generic-label row for a colliding number was assigned to the tower unit (its area matched the Armani unit).
6. **Inconsistent building labels**: 74 units appear under more than one building name (generic `Burj Khalifa` / `Armani Hotel and Residences` vs a zone label); 98 units appear only under generic labels, so `usage` is null for them. `Armani Hotel and Residences` in `April To Dec` is applied to floors 11–86 and is therefore not evidence of an Armani unit.
7. **No conflicting areas or bedroom counts** were found for any unit after the sq ft normalisation (each unit has exactly one sq m area).
8. **Duplicate rows**: each procedure is repeated for every seller and buyer and again across the four files (3156 tower rows → 868 distinct transactions). The broker's own notes mark many rows as duplicates.
9. **Header defects**: first header cell of `Full (Before April)` is a date value instead of a column name; unnamed note columns; trailing-space variant `Burj Khalifa Zone 2B `; `beds` uses both `0` and `studio`; text placeholders `NULL`, `#N/A`, `null`, `0` in project/land columns; LandNumber lookups 102/119/211 on a few tower rows are wrong (tower = 155).
10. **PropertyTypeEn is inconsistent** (the same unit is "Flat" in one row and "Unit" in another), so it cannot be used as a type classifier; only "Office" is meaningful.
11. **Outlier**: unit 10707 = 1,949.03 sq m with a 73,000,000 AED delayed-sale record (2022) — kept as given.
12. **Listing files**: `Probability` is empty in all rows; the `Date` column has no stated meaning; units 5906, 5205 and 2704 repeat across files; one non-tower row (unit T0103, Trade Center Second) occurs in two files.
13. **Stock list** has no unit numbers, so it cannot be joined to units; several sizes match stack areas (e.g. 548, 1096, 1639, 1778, 2008–2058 sq ft).
14. **Statistic file**: the listed counts add to 1080; the studio row's sales text contains an obviously incomplete price figure — kept verbatim in 2.7.
