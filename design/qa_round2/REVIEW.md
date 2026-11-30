# Only Burj — independent QA, round 2

Build reviewed: `site/_preview.html` rebuilt from `index.src.html` (i18n: 256 literals wrapped, 0 untranslated). Standard set `design/shots_dev3/` (all 15 viewed) plus 139 own captures in this folder, measurements in `_notes.json`. Browser is SwiftShader (tier 0, opaque-glass fallback); frame rate not judged. Console errors and failed requests over the whole pass: **0**.

## 1. Scores

| # | Criterion | Score | R1 | Evidence |
|---|---|---|---|---|
| 1 | First-impression impact | 8 | 7 | `d1440_home_night_en.png` is close to a cover: tower 81 % of height, brightest object, halo. `d1440_home_day.png` is clean and the tower now leads, but it is a thin grey-blue column over beige massing with ~40 % of the frame under panels; pleasant, not arresting. |
| 2 | Tower beauty, day | 8 | 6 | `shots_dev3/01_home_day.png`: blue-steel, clearly apart from the city, no speckle. Close-ups (`office_day.png`, `slice_day.png`, `w1280_unit_day.png`) are convincing glass with floor lines and setbacks. Top third at rest is flat grey with no gradient (`d1440_home_day.png`, y 200-320). |
| 3 | Tower beauty, night | 9 | 7 | `d1440_home_night_en.png`, `spire_night.png`: warm bands, dark mechanical bands, lit upper levels and spire, soft crown halo; no cut-out look. Close-up banding (`slice_night.png`) holds. |
| 4 | City believability | 8 | 7 | Haze, sea, Palm coastline, night windows and arterials are good (`w1280_home_night.png`, `district_day.png`). Dubai zoom now labels the tower (`dubai_day.png`) but at night it is a dot (`dubai_night.png`); day blocks are uniform beige; night podium water is a flat teal sheet (`podium_night.png`); OSM typos shouted in caps (`shots_dev3/08_nearby.png`). |
| 5 | UI polish | 8 | 7 | One coherent glass system, theme follows sky, caveat on a pill, no dock/legend collisions at 1100-1920. Remaining: truncated select value (`mode_view_day.png`), HUD chip over the legend (`spire_day.png`), dock clipped at 900 (`w900_home_night.png`), detached compass (`w1100_home_day.png`), labels ghosting through the sheet (`m_landscape_unit_day.png`), lingering 'Whole tower' active pill. |
| 6 | Card hierarchy | 9 | 9 | `shots_dev3/02_unit_card.png`, `armani_905_day.png`, `office_day.png`, `m400_unit_snap1_night_en.png`: number, type, three tiles, price in order; em dash for missing sale; evidence labels quiet and present. |
| 7 | Mobile | 7 | 6 | No overlap between `#panX`, `#panY`, `#legend`, dock at 400 and 360 (rects measured), no horizontal scroll, full sheet is opaque with header hidden (`m400_snap2_day_ru.png`), landscape has a scene (`m_landscape_night.png`). But the tower fills 49 % of the viewport (42 % at 360), chrome is ~257 px vs the 104 px budget (`m400_snap0_day_ru.png`), the tour card buries the scene (`m400_tour_day_ru.png`), select value and peek line truncate. |
| 8 | Motion quality | 8 | 8 | Intro frames correct and driven by real values (`intro_night_t1_3.png`: 1,033 / 380 m / level 105), Skip present, reduced-motion page complete (`reduced_motion.png`), hover pill (`hover_day.png`), Esc closes tour. Tween smoothness not verifiable in software GL. |
| 9 | Honesty of data | 9 | 7 | Caveat pill fully visible, unclipped, at 360/400/844x390/900/1100/1280/1440/1920 in both skies; window view carries 'Reconstruction from OSM massing, not a photograph · facing W' plus bearing strip (`window_night_en.png`, `m400_window_night_en.png`); sample pin says 'пример метки, не объявление' (`stock_empty.png`, `stock_removed_tab.png`); interpolated/computed/candidates all present; invalid unit not invented (`search_invalid.png`). Only gap: caveat hidden at the 92dvh sheet, where no scene is visible either. |
| 10 | Brand fit | 9 | 8 | Wordmark, palette, Montserrat 800 caps, one Playfair phrase, calm tone RU/EN; dark UI with night, ivory with day. View-mode legend (green/terracotta/yellow, `mode_view_day.png`) is the one off-palette spot. |

## 2. Average and minimum

Average **8.3**. Minimum **7** (mobile).

## 3. VERDICT: REJECT

No criterion is below 7, but the average is 8.3 against the required 8.5. This is a narrow miss, not a failed build: the round-1 blockers are gone. What separates it from 8.5 is the mobile frame, the day hero and a handful of collisions/truncations.

## 4. Would an apartment owner say wow in the first 3 seconds?

**Yes at night, not quite by day.** The night intro and rest frame deliver a real moment with the tower as the only luminous object; the day frame reads as a tidy architectural model, and on a phone the tower is under half the screen behind three rows of controls.

## 5. Status of round-1 fixes

| R1 # | Fix | Status | Evidence |
|---|---|---|---|
| 1 | Day tower glass, apart from city | Resolved (top third still flat) | `d1440_home_day.png` vs `shots_dev2/01` |
| 2 | Night top third and crown | Resolved | `spire_night.png`, `d1440_home_night_en.png` |
| 3 | Tower size at rest, compact home panel | Resolved at 1100-1920 (80-84 %); 77 % at 1280x720; 48 % at 900 | `_notes.json` tb.frac |
| 4 | Mobile 92dvh sheet show-through | Resolved | `m400_snap2_day_ru.png`, `.bar`/`.lens` hidden, opaque |
| 5 | Caveats hidden/ellipsised | Resolved | every width; `.hint` visible, wraps |
| 6 | Theme follows sky | Resolved | `lightOS_night.png` data-theme=dark; `darkOS_day.png` light |
| 7 | Caveat on a pill | Resolved | `slice_day.png`, `window_night_en.png` |
| 8 | Dubai zoom: tower beam/label, collisions | Partial: day good, night beam invisible | `dubai_day.png`, `dubai_night.png` |
| 9 | Dock clipping 861-1240 | Partial: fits at 1100, clips at 900 | `w1100_home_day.png`, `w900_home_night.png` |
| 10 | Window reconstruction chip + bearing strip | Resolved | `window_day.png`, `window_night_en.png` |
| 11 | Phone landscape | Resolved (scene present; unit sheet takes 55 %) | `m_landscape_night.png`, `m_landscape_unit_day.png` |
| 12 | Rail thumb through '400' | Resolved | `d1440_home_day.png` |
| 13 | Day moiré | Resolved | `w1100_home_day.png` |
| 14 | Dock active-state pile-up | Partial: Floor section now underlined; 'Whole tower' still holds an active pill | `top_night.png`, `top_closeup_day.png` |
| 15 | Swatch borders, literal, top-view blob | Resolved | `top_day.png`, `top_night.png`, i18n 0 untranslated |

Owner complaints (FEEDBACK.md 1 and 2): fixed and still fixed; rects do not intersect at 400 and 360 in three states.

## 6. Prioritised fix list

| # | Severity | What | Where | Change |
|---|---|---|---|---|
| 1 | major | Mobile portrait: tower fills only 49 % of the viewport; control chrome is ~257 px against the 104 px rubric budget. | `m400_snap0_day_ru.png, m400_snap0_night_en.png; towerBox frac 0.49 (0.42 at 360 px); .bar 96 px + .lens 73 px + #panX 22 + .hint 34 + .stagebtns 32` | Mobile rest pose: tower >= 68 % of the free height between .lens bottom and sheet top (frame from y=190 to y=740 at 400x860). Collapse .lens to the single 'Lens' pill already used in landscape (saves ~33 px legend row), move #panX into the dock row behind a toggle (spec 6), keep caveat as one 10 px two-line pill. Target chrome <= 180 px. |
| 2 | major | Day rest frame is pleasant but not a cover: top third of the tower (above ~level 110) is flat grey with no sky gradient, and the city is uniform beige boxes of the same saturation as the ground. | `shots_dev3/01_home_day.png, d1440_home_day.png (tower y 200-320); tower shader, zone tones 'Technical'/'Communications'` | Carry the glass sky-gradient and 0.35 fresnel through levels 109-163 (tint mix <= 0.15 for technical/communications zones in zone mode at > 900 m), add a soft sun-side highlight strip (+12 % luminance on the SE wing). Darken near-building bases to #A99E8C and lighten ground to #EDE6DA so buildings separate from ground by >= 15 % luminance. |
| 3 | major | 861-1000 px width: dock still clips ('District ·' cut, Tour unreachable without scroll) and the tower drops to 48 % of height. | `w900_home_night.png, w900_home_day.png; .stagebtns scrollWidth 524 vs clientWidth 431; towerBox frac 0.48` | Below 1000 px switch to the mobile shell (raise the breakpoint from 860 to 1000 px), or set dock button padding 9 -> 6 px and font 11 px and side panel 340 -> 300 px so scrollWidth <= clientWidth; rest pose >= 75 % height. |
| 4 | major | Colour-mode select truncates its own value ('Вид по фото из объя…', 'Transaction price, AE…', 'View from listi…'). | `mode_view_day.png, mode_ppsf_night.png, m400_mode_view_night_en.png; #mode inside .field` | Desktop: let .field for #mode grow to fit (min-width 184 -> max-content, cap 260 px) and shrink #fbeds; mobile: shorten option labels through B() ('Вид по фото', 'View (photos)', 'Цена сделки', 'Deal price'). |
| 5 | major | Altitude HUD chip covers the legend when the rail thumb is in the top ~15 % (spire, level 160+). | `spire_day.png, spire_night.png; #hud vs #legend rows 3` | Clamp #hud top to legend.bottom + 8 px (>= 216 px at 1440) and let the pointer notch slide; never overlap .lens. |
| 6 | major | Scene labels show through the bottom sheet / side panel in tier-0 (94 % opaque glass): 'AI OPERA' beside the unit tags, 'DUBAI FOUNTAIN' inside the home sheet. | `m_landscape_unit_day.png, m400_snap1_day_ru.png; #labels .lab vs #side` | Hide any label whose box intersects #side, .lens, .bar (already collected as [data-label-avoid]; apply to the live sheet rect after snap/drag, re-run placement on setSnap), or set #labels z-index below panels with opaque fallback 100 % on tier 0. |
| 7 | major | Night whole-Dubai zoom: the tower is a 6 px dot, the champagne beam added for day is almost invisible. | `dubai_night.png (compare dubai_day.png); beam material` | Night beam colour #F5E6CC, opacity 0.85, 2 px, additive; add a 24 px radial glow at the base. Day beam opacity 0.6 -> 0.8. |
| 8 | polish | Mobile tour card covers ~40 % of the scene, overlaps the altitude rail, and its 'Open the level' button wraps to two lines. | `m400_tour_day_ru.png; #tour vs #panY` | On <= 860 px dock the tour caption into the bottom sheet (snap 1, 36dvh) or cap it at 180 px with sources collapsed behind 'Sources (9)'; hide #panY while the tour is open; button white-space:nowrap, font 11 px. |
| 9 | polish | 'Whole tower' keeps a grey active pill after reset as if it were a mode; compass floats detached above the dock at <= 1100 px. | `top_closeup_day.png, armani_905_day.png, w1100_home_day.png, w900_home_night.png; #breset.on, #compass` | Remove the active state from #breset entirely (momentary press only). At <= 1240 px anchor the compass to the dock's right edge on the same baseline (or top-right under the header cluster) with the glass token, not free over buildings. |
| 10 | polish | Duplicate source links in one line ('bayut.com · bayut.com', 'burjkhalifa.ae' twice, 'armanihotels.com' twice). | `shots_dev3/02_unit_card.png, tour_1_night_en.png, podium_night.png; source link renderer` | De-duplicate by hostname for display and append a count ('bayut.com (2)'), or show the path tail so the two links are distinguishable. |
| 11 | polish | RU level card and floor diagram mix languages (diagram: 'Море', 'Опера', 'Фонтан' next to 'Sky View', 'Boulevard', 'Souk'; use text fully English); Nearby labels carry OSM typos in caps ('AL SHHAAB SCHOL FOR BASIC EDICATION'). | `level124_day.png, shots_dev3/08_nearby.png` | Diagram: one language per locale (proper names in Latin for both, generic nouns translated in both). Verbatim English data fields: prefix with a muted 'источник, англ.' tag. School labels: keep the OSM name but title-case it and cap at 22 characters like other labels. |
| 12 | polish | Mobile peek line ellipsises the sale date ('продажа DLD 2022-…'); night podium close-up sits on a flat teal polygon sheet. | `m400_tour_day_ru.png (peek), podium_night.png, armani_905_night_en.png` | Peek: drop the unit type from the line on < 420 px so the date fits, never ellipsis a date. Night lake: #10303C with 6 % champagne specular noise and fog-fade to ground within 150 m of the camera. |

No blockers remain. Fixes 1-3 alone should move mobile, first impression and day tower enough to clear 8.5.

## 7. Good — do not touch

- Night rest frame and intro sweep with the real-value counter; crown halo and lit upper levels.
- Close-up glass shader by day (floor lines, setbacks, selection plate) and the warm band shader by night.
- Unit card structure, tiles with evidence labels, em dash for missing values, compare table with joining line.
- Caveat pill and its behaviour at every width; window-view reconstruction chip and bearing strip.
- Stock flow: labelled sample pin, real pin with AED and USD after saving, clean removal back to the pitch state.
- Mobile full-sheet state (opaque, header hidden), landscape layout with the 'Lens' pill, no-overlap layout of sliders, legend and dock.
- Theme following the sky; Data tab QA table; tour captions with confidence and sources.
- Zero console errors.
