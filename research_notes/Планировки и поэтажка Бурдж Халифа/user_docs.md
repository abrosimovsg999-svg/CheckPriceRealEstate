# Broker's Google Drive folder — file-by-file findings

Folder `1LiCF81P_lraWmMtg-I0j2MPlu6btGDrK` → subfolders `Brochure ` (1 PDF) and `Data Base Burj Khalifa / All units Just Data` (everything else).
Total non-folder files: 41 = 5 PDF, 1 DOCX, 2 XLSX (ignored here), 7 PNG screenshots, 26 JPG.

Rule used: only what is printed/drawn. Anything computed or inferred is marked **(computed)** / **(inference)**.
Private names/phones in the documents were not copied.

## How the files were read

| Mechanism | Result |
|---|---|
| `read_file_content` | Worked for all PDFs and the DOCX (text only). |
| `download_file_content` | Worked for every file under 10 MB (binary saved by the harness, images also shown inline). |
| `download_file_content` on the two brochures (18.7 MB, 16.5 MB) | **Refused**: "over Google's 10 MB limit for downloads through this connector". Direct HTTP download also fails (files are not public — Google sign-in page). **Pages of the two brochures were therefore never seen as images; only their text layer was read.** |

## Which files/pages contain plans

| File | Page | What | Copied to `site_assets/plans/` |
|---|---|---|---|
| BK_CS_UNIT_13301_FLOOR_PLAN.jpg | – | Shell & core whole-floor plan, Corporate Suite 13301 | `bk_corporate_suite_13301_level133_shell_core_plan.jpg` |
| BK_CS_UNIT_13101_FLOOR_PLAN.jpg | – | Same drawing, Corporate Suite 13101 (file stored rotated 90°) | `bk_corporate_suite_13101_level131_shell_core_plan.jpg` |
| Sales offer CS-131-13101 (2023) | 3 | "UNIT PLAN" = the 13101 image | (same as above) |
| Sales offer CS-133-13301 (2023) | 3 | "UNIT PLAN" = the 13301 image | (same as above) |
| Sales offer CS-133-13301 (2024) | 3 | "UNIT PLAN" = the 13301 image | (same as above) |
| Sales offer CS-133-13301 (2024) | 4 | "Level 128 to 134 Corporate Suites" illustrative fit-out + legend 1–22 | `bk_corporate_suites_levels128-134_fitout_layout_legend.jpg`, `..._plan_only.jpg` |
| Снимок экрана 17.17.16.png | – | Crop of the shell & core plan | `bk_corporate_suite_shell_core_plan_screenshot.jpg` |
| Снимок экрана 17.30.19 / 17.39.29 / 17.40.02 / 17.40.24.png | – | Whole view + three zooms of the fit-out plan (same as offer p.4) | not copied (duplicates of p.4) |
| 12228.jpg | – | SOM tier diagram with thumbnail floor plates | `bk_som_tiers_typical_floor_plates_diagram.jpg` |

**No residential floor plate, no residential unit plan and no key plan exists anywhere in the folder** (as far as could be seen; brochure pages unseen — see gaps). **No drawing has a north arrow, wing labels or view labels.**

---

## 1. Corporate Suite unit plans — `BK_CS_UNIT_13101_FLOOR_PLAN.jpg`, `BK_CS_UNIT_13301_FLOOR_PLAN.jpg`

Emaar sheet "BURJ KHALIFA / CORPORATE SUITES". Header table:

| Unit no. | Loc. code | Total area |
|---|---|---|
| 13101 | BURJ KHALIFA CS-131-13101 | 8,807 SQ.FT |
| 13301 | BURJ KHALIFA CS-133-13301 | 8,807 SQ.FT |

The linework of the two sheets is identical; only the header differs. Room tags on the drawing are `T128-134-0xx` (stairs `T129-ST-T12`, `T129-ST-T13`), i.e. the drawing is a typical floor for levels 128–134 **(inference from the tag format; the 2024 offer p.4 prints "Level 128 to 134" explicitly)**.

What is drawn:
- One unit = the whole floor. Central **ELEV LOBBY** (T128-134-001), marked "W.P. A CENTER OF TOWER".
- Triangular core in three blocks around the lobby:
  - long block: three passenger lifts in a row tagged **BD4, BD5, BD6**; **STAIR T12** and **STAIR T13**; VESTIBULE ×2 (011, 014); IT CLOSET (012); PLUMB CLOSET (013);
  - block with two larger lift shafts (one tagged **BS/F**, the other only partly legible), a large blank shaft between them, SERV VEST (005, 006), 11KV RISER (009), EM 11KV RISER (018), ELEC CLOSET (008), EM ELEC CLOSET (010), STORAGE (017);
  - small block: MECH CLOSET (007), JANITOR CLOSET (015), SECURITY CLOSET (016), a wet room.
- CORRIDOR 002, 003, 004 lead from the lobby between the blocks to the perimeter.
- Usable area is a continuous ring around the core tagged as two rooms: **BOUTIQUE OFFICE T128-134-024** and **BOUTIQUE OFFICE T128-134-025**. Room 025 includes a large rounded lobe with two round columns that projects beyond the rest of the outline on one side.
- Outline: compact, irregular rounded three-lobed shape — not three long wings.
- Not on the drawing: north arrow, dimensions, wing names, view labels, terrace label, sq m, key plan.
- Disclaimer: dimensions approximate, drawings not to scale, actual area may vary.

## 2. Emaar sales offers (3 PDFs)

| | CS-131-13101 | CS-133-13301 | CS-133-13301 |
|---|---|---|---|
| File | `...13101 \| Emaar Sales Offer--1696855843624.pdf` | `...13301 \| Emaar Sales Offer--1696851520418.pdf` | `...13301 _ Emaar Sales Offer--1729851538172.pdf` |
| Pages | 3 | 3 | 4 |
| Offer date (p.1) | 09/10/2023 | 09/10/2023 | 25/10/2024 |
| Project | Downtown Dubai | Downtown Dubai | Downtown Dubai |
| Type / Unit model / "Bed Rooms" | Office / 01 / Boutique Office | Office / 01 / Boutique Office | Office / 01 / Boutique Office |
| Total area | 8807 sq ft | 8807 sq ft | 8807 sq ft |
| Plot area | NA | NA | NA |
| Selling price (AED, excl. VAT) | 47,326,888.00 | 48,076,888.00 | 48,076,888.00 |
| Purchase price incl. 5% VAT (p.2) | 49,693,232.40 | 50,480,732.40 | 50,480,732.40 |
| Price per sq ft **(computed)** | 5,373.78 | 5,458.94 | 5,458.94 |
| Estimated completion date | 2023-11-01 | 2023-11-01 | 2024-12-02 |

Payment plan (p.1–2, identical structure in all three): 15% 1st instalment on the offer date · 10% on handover · 10% at 3 months · 10% at 6 · 5% at 9 · 10% at 12 · 10% at 18 · 10% at 24 · 10% at 30 · 10% at 36 months from handover. 5% VAT on every instalment.

Other printed terms (p.1): DLD fee 4% of net price + AED 3,000 oqood fee; prices/availability subject to change; offer valid 24 hours.

Not stated in the offers: service charges, parking, views, floor height, sq m.

Page 3 of each = the unit plan from section 1.

### 2024 offer, page 4 — "Level 128 to 134 / Corporate Suites / Total area: 8,807 Sqft."

Printed text: each Corporate Suite is sold in "Shell & Core" condition — concrete floors, exposed concrete structure overhead, no finishes, ceilings or lighting. Allowance for up to 75 mm build-up from base slab to finished floor. Ceiling heights minimum 3100 mm from finished floor, up to 3600 mm subject to coordination. All floors fully sprinklered. Elevator lobbies are unfinished and form part of the Corporate Suites allotment. Layout is illustrative; the owner may custom-design the floor.

Legend: 1 Reception · 2 Waiting · 3 Majlis · 4 Executive Suite · 5 Private Office · 6 Open office · 7 Workstation · 8 Restroom · 9 Pantry · 10 Conference · 11 Breakout Zone · 12 File/Copy/Fax · 13 Closet · 14 Network Room · 15 Closet · 16 Executive Secretary · 17 Semi-Private office · 18 Staff Break Area · 19 Storage · 20 Service Lift · 21 Passenger's Lift · 22 Terrace.

Numbers found on the plan: 1 (reception desk in the central lobby), 2, 4, 5 (×9), 7 (×8), 8 (×2), 9 (×2), 10, 11 (×3), 12, 13, 16, 17 (×3), 19, 20 (×2), 21 (×3).
Numbers **not found** on the plan: 3, 6, 14, 15, 18, **22 (Terrace)** — so the plan does not show where the terrace is.
Lifts: three passenger lifts (21) in a row in the long core block, two service lifts (20) in another block.

## 3. Screenshots ("Снимок экрана 2024-10-25 …")

| File | Content |
|---|---|
| 17.17.16 | Crop of the shell & core plan (section 1), no header. |
| 17.30.19 | Whole fit-out plan from the 2024 offer p.4 (small, 754 px). |
| 17.39.29 | Zoom, one end of the fit-out plan: 11, 11, 10, 4, 9, 16, 2, 21 ×3, 5, 7, 8. |
| 17.40.02 | Zoom, middle: 1 (reception), 2, 9, 16, 12, 8, 5, 13, 19, 20 ×2, 21 ×3, 7, 17, 11. |
| 17.40.24 | Zoom, other end: 20 ×2, 13, 8, 9, 17 ×2, 7 ×5, 5 ×4, 11. |
| 20.59.15 | Instalments 1–6 of the 2024 offer for 13301 (same figures as the PDF). |
| 20.59.31 | Instalments 7–10 and purchase price AED 50,480,732.40. |

No DLD/portal data and no stacking information in any screenshot.

## 4. `12228.jpg` — SOM tier diagram (1000×818 px)

Tower elevation colour-banded by tiers 0–27 ("TOWER BASE" … "TOP OF PINNACLE") with thumbnail plates:

| Level | Tier | Shape visible |
|---|---|---|
| 7 | 0 | Full Y, three long wings, corridor along each wing with units both sides |
| 19 | 1 | Full Y, slightly shorter |
| 43 | 4 | Y, shorter wings |
| 76 | 7 | Y, short wings |
| 99 | 9 | Compact three-lobed plate around a triangular core |
| 122 | 10 | Compact three-lobed |
| 124 | 11 | Compact, one lobe reduced |
| 139 (digit unclear, may be 138) | 12 | Shield shape |
| 144 | 13 | Shield shape |
| 156 | 16 | Small rounded plate |
| Spire 1 | 22 | Tiny |
| Spire 3 | 24 | Tiny |

Unit numbers, areas and bay counts are not legible at this resolution. No north arrow.

## 5. `Burj Khalifa Brochure.pdf` (16.5 MB) — text only, pages not seen

Emaar factsheet (footer "0969_BK_Factsheet new.indd", 27/03/13). Text facts:
- 900 residences on levels 19 to 108: studios, 1, 2, 3 and 4-bedroom apartments.
- Armani Residences: levels 9 to 16, 144 one and two-bedroom suites. Armani Hotel Dubai: 160 guest rooms and suites (levels not stated).
- Corporate Suites: highest levels, 37 floors; top three floors merge into a single office; entrance lobby at the concourse; valet parking; express lifts to a lobby lounge on level 123.
- At the Top observatory on level 124 (outdoor terrace); At.mosphere on level 122 (views of the Arabian Gulf); world's highest swimming pool on level 76.
- Five pools: two in the tower, two in the club annex, one in the hotel.
- The Offices: 12-storey annex with direct access to the tower and The Dubai Mall.
- 3,000 parking spaces on four levels. 57 elevators; observatory lifts 10 m/s, 60 seconds.
- 828 m (2,716.5 ft); over 200 storeys including 158 habitable levels; 5.67 million sq ft built-up; 11,500+ occupants.
- Residence lobby: café and store; children's day care centre; tennis facilities.
- Not in the text: wing names, per-wing entrances, views by direction, sky lobby levels (other than 123), units per floor, any floor plan caption.

## 6. `The Residences Burj Khalifa EN.pdf` (18.7 MB) — text only, pages not seen

This is the brochure of a **different Emaar project, "The Residence – Burj Khalifa"**, described as "situated right next to the majestic Burj Khalifa" with direct access to Fashion Avenue and Dubai Mall. Marketing text and a Downtown location map only (labels: Dubai Opera, Dubai Fountain, Old Town, Burj Park, etc.). No levels, unit counts, areas or plan captions in the text. Not usable for the tower's layout.

## 7. `Discription.docx`

Two broker listing texts (EN + RU translation) for Corporate Suite floors:
1. Shell and core, 8,806 sq ft, "spreads across the floor on the highest levels"; views of "the whole of Dubai including the Dubai Fountain, Sheikh Zayed Road, the Sea, Dubai Opera and DIFC"; 14 allocated parking spaces in the basement. Amenities: Sky Lounge on the 123rd floor; business centre on the 43rd floor; meeting rooms on the 43rd and 76th floors; grocery on the ground floor; two tennis courts; gym and two pools; internal access to Dubai Mall. "1.85 million sq ft residential, 300,000 sq ft office".
2. Shell & core office in Corporate Suites, 360° views, Corporate Club lounge via the Sky Lobby, fibre up to 10 GB/s; cash price AED 31,173,492 + VAT, tenanted (level not stated). "900 luxury residences, 37 premium office floors".

These are broker claims, not developer documents.

## 8. Other images

- `12218.jpg` — rendering of the tower exterior. No data.
- `onliner_khalifa_03.jpg` — satellite map of the Dubai coast with a "Burj Dubai" marker. No layout data.
- Photos `IMG_2209, 2211, 2213, 2214, 2224, 2227` and `FOXR0229 … FOXR0279` (21 files): 3 checked (IMG_2214, IMG_2209, FOXR0229) — interior photos of an empty shell & core office floor (lift lobby with two lift doors, curved full-height glazing, round concrete columns, a high view over the Sheikh Zayed Road side **(inference)**). The other 18 were not opened.

## Gaps

- Brochure pages could not be viewed (10 MB connector limit). If either brochure contains plans or a stacking diagram, they are not captured here. Fix: re-upload them split or compressed below 10 MB, or export the relevant pages as images.
- No source in the folder gives compass orientation, wing names or a view-by-direction mapping.
- No residential plans of any kind in the folder.
- Service charges are not stated anywhere.
- Terrace location on the corporate floors is not marked on the plans.

## Дополнение: просмотр обоих PDF из папок Brochure и All units Just Data (после открытия доступа)

- «The Residences Burj Khalifa EN.pdf» (26 стр.): маркетинговая брошюра соседнего здания «The Residence | Burj Khalifa». Планов этажей и квартир нет. В модель не вносилось.
- «Burj Khalifa Brochure.pdf» (12 стр., Emaar Factsheet 2013): все страницы просмотрены как изображения, планов этажей нет. Подтверждает уже учтённое: 900 квартир на уровнях 19–108, Armani Residences — уровни 9–16, 144 сьюта; Corporate Suites — 37 этажей, верхние три объединены, вход на Concourse, лаунж на уровне 123; Armani Hotel — 160 номеров; 3 000 мест парковки на четырёх уровнях. Новое: «The Offices» — 12-этажный аннекс с прямым входом в башню и Dubai Mall (в реестре DLD уровни аннекса не относятся к башне).
