# File formats

All CSV files are UTF-8 with a header row. Empty cell = not known (never write a guess).

## work/units.csv — one row per unit (required)

| column | required | meaning |
|---|---|---|
| unit | yes | Unit number exactly as the registry writes it. Must be unique. If two buildings on one plot reuse numbers, keep only the subject building (filter by the registry's building id). |
| floor | yes | Integer level the registry gives. Must exist in levels.csv. |
| position | no | Position code on the floor (often the last two digits of the unit number). Used as the cell label and for ordering. |
| order | no | Number that fixes the order of units around the floor when it differs from the position code. |
| kind | no | flat / office / shop / hotel … (default flat). |
| bedrooms | no | Integer; 0 = studio. Leave empty for non-residential. |
| area | yes | Registered area in the unit set by `area_unit` in config.json (sqm or sqft). Required because the cell width is drawn from it. |
| source | no | URL or name of the dataset this row came from. |
| any other column | no | Copied into the unit card as-is (parking, balcony area, registry id, view from a document…). Do not add owner names, phones, emails or notes about people. |

## work/levels.csv — one row per level, contiguous (required)

| column | required | meaning |
|---|---|---|
| level | yes | Integer. Use negative numbers for basements and 0 for ground; put the printed name in `label`. No gaps. |
| label | no | What people call the level: G, B1, M, 12A … |
| category | yes | residential, hotel, office, retail, amenity, mechanical, parking, observation, unknown — or your own; colours and labels come from `categories` in config.json. |
| use | no | One line: what is on this level. |
| elevation_m | no | Published height of the floor above ground. Leave empty when not published: the build interpolates between published anchors and marks the level "interpolated". |
| elevation_source | no | Where the elevation comes from. |
| scale | no | Footprint scale for this level (1 = full footprint, 0.6 = the plate is 60 % of it). Only from evidence of setbacks. |
| confidence | no | high / medium / low. |
| source | yes for QA | URLs separated by ` | `. |
| notes | no | Conflicts between sources, caveats. |

## work/config.json

See `assets/config.example.json`. Keys: `name`, `city`, `area_unit` (sqm|sqft), `currency`, `default_floor_height_m` (only used to extrapolate beyond published elevations), `categories` ({"residential": ["Residences", "#c9b08a"], …}), `sources` ([{"t": "what", "u": "https://…"}]), `notes` (known gaps, shown on the Sources tab), `layout`:

```json
"layout": [
  {"from": 1, "to": 20, "start_bearing": 300, "dir": 1, "basis": "document",
   "evidence": "Developer key plan, sheet 'Typical floor 1-20', north arrow read from the drawing."},
  {"from": 21, "to": 45, "start_bearing": 300, "dir": 1, "basis": "reconstruction",
   "evidence": "No plate found. 14 of 16 window-photo observations fit; runner-up hypothesis 6 of 16. Chosen on the same data."}
]
```
`start_bearing` = compass bearing (from the building centre) of the point on the footprint where the first unit starts; `dir` = 1 clockwise, -1 counter-clockwise; `basis` ∈ document | reconstruction | schematic.

## work/listings.csv (optional) — listings with a KNOWN unit number

unit, url, title, deal (sale|rent), price, view_text (the broker's words, verbatim), photo_observation (what you saw through the window in the photos), photo_sector (your landmark label), matches_registry (true|false).

## work/stock.csv (optional) — the broker's stock

unit (may be empty), bedrooms, area, price, note.

## work/view_evidence.csv (for scripts/view_fit.py)

unit, landmark — one row per window-photo observation; `landmark` must equal a label in site/context.json.
