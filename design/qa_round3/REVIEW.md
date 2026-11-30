# Only Burj — independent QA, round 3

Build reviewed: commit 38c14d2, `site/_preview.html` rebuilt from `index.src.html` (i18n: 256 literals wrapped, 0 untranslated). Standard set `design/shots_dev4/` (all 15 viewed) plus about 220 own captures in this folder; contact sheets are the `_sheet_*.png` files, measurements in `_notes_*.json`. Browser is SwiftShader (tier 0, opaque-glass fallback); frame rate not judged. Console errors, page errors and failed requests over the whole pass: **0**. `build/e2e/e2e.js` runs green.

## 1. Scores

| # | Criterion | Score | R2 | Evidence |
|---|---|---|---|---|
| 1 | First-impression impact | 8.5 | 8 | `w1440_home_night.png` is a cover: tower 82 % of height, only luminous object, crown halo. `w1440_home_day.png` now reads as blue glass against a beige city and the eye lands on it first; it is still a clean architectural model rather than a photograph-grade cover, and panels take the right third. Phone frame finally lets the tower fill the free area (`m400_day_snap0.png`). |
| 2 | Tower beauty, day | 9 | 8 | `_crop_tower_top.png` (dev3 / dev4 side by side): the grey top third is gone, sky gradient and floor lines run to the spire base. Close-ups hold: mullions, floor lines, setbacks, dark mechanical bands (`stock_added_card.png`, `armani_905_day.png`, `slice_only_day.png`). Spire itself is a plain grey rod. |
| 3 | Tower beauty, night | 9 | 9 | `w1440_home_night.png`, `office_11201_night.png`, `unit_7802_bottom_night.png`: warm bands per floor, dark mechanical bands, lit crown with halo; nothing reads as a cut-out. |
| 4 | City believability | 8 | 8 | Haze, sea, Palm and World islands, night windows and arterials are good (`district_day.png`, `dubai_day.png`, `dubai_night.png` now has a visible beam, glow and label). Against that: neighbouring towers block or swallow the camera at low altitude (`hud_low_day.png`, `podium_close_day.png`), top view from home has no tower (`top_nosel_day.png`), night lake is a flat sheet with a dot grid (`podium_close_night.png`), phone Dubai zoom does not mark the tower (`m400_night_dubai.png`). |
| 5 | UI polish | 8 | 8 | One coherent glass system, both themes; select no longer truncates (7 modes measured, text 238 px in a 283 px field at worst); compass sits in the rail; no dock clipping at 900-1920. Remaining: HUD chip over dock and caveat at the bottom of the rail (`hud_low_day.png`), blank frame in top view with section off (`bugB_2_top_sliceoff_day.png`), action row wrap at 1100 (`w1100_unit_night.png`), native selects in the stock form and Data tab (`tab_src_bottom_day.png`). |
| 6 | Card hierarchy | 9 | 9 | `shots_dev4/02_unit_card.png`, `search_2213.png`, `office_11201_night.png`, `m400_night_unit_auto.png`: number, type tags, three tiles, price in that order; em dash where no sale; own stock price gets its own labelled block (`stock_added_card_top.png`); caveats quiet and present. |
| 7 | Mobile | 8 | 7 | 400 and 360 px: tower box 67 % / 62 % of the viewport and about 97 % of the free band between lens and dock (was 49 % / 42 %); `#panX` now lives in the dock row, no rect intersections between `#panX`, `#panY`, `#legend`, dock, caveat in 9 states per width; no horizontal scroll (scrollWidth = innerWidth everywhere); peek line shows the full date; tour docked and rail hidden while touring. Not a 9: top chrome 120 px vs 104, half the dock (incl. Tour) is behind a scroll, 'Exit' clipped at 360 (`m360_day_tour.png`), spire under the header at the half sheet (`m400_day_snap1.png`). |
| 8 | Motion quality | 8 | 8 | Intro frames correct and tied to real values (`_sheet_intro.png`: 0/0/G, 1,033/380 m/105, 1,075/759/163), Skip present, reduced-motion page complete (`reduced_motion_day.png`), hover pill (`hover_day.png`), Esc closes the tour, deep link lands at rest (`deeplink_en_day.png`). Tween smoothness not verifiable in software GL; the two top-view states above end in a broken frame. |
| 9 | Honesty of data | 9 | 9 | Caveat pill present and unclipped at 360/400/844x390/900/1100/1280/1440/1920 in both skies; the phone/tablet short form keeps all three notions ('OSM · высоты частично оценочные · подсветка декоративная'). Card keeps '(интерполяция)', '(расчёт)', 'реконструкция, вид не подтверждён', 'кандидаты ±1 sq ft'; window view carries 'Reconstruction from OSM massing, not a photograph' (`window_night.png`, `m400_day_window.png`); sample pin says 'пример метки, не объявление' (`tab_stock_day.png`); invalid number is refused, not invented (`search_invalid.png`); Data tab lists what the model does not contain (`tab_src_bottom_day.png`). No fake listings, prices, reviews or ads found. Only lapse: the HUD chip can cover the caveat for about 2 s. |
| 10 | Brand fit | 9 | 9 | Wordmark, graphite/ivory/mocha/champagne, Montserrat 800 caps, exactly one Playfair phrase, calm tone in RU and EN, no emoji or exclamation marks. The view-mode legend (blue/green/terracotta/yellow, `mode_view_day.png`) is still the one off-palette spot. |

Contrast: every text node inside panels was computed against its resolved background in both themes at 1440 and 400 px; none falls below 4.6:1 (muted #6B635A on #F5F1EA about 5.3:1; #B3A99C on #111111 about 8:1). Scene labels rely on a halo and read cleanly in all captures.

## 2. Average and minimum

Average **8.55**. Minimum **8** (city, UI polish, mobile, motion).

## 3. VERDICT: ACCEPT

Average 8.55 against 8.5, no criterion below 7. This is a narrow pass, not a comfortable one: the main paths an owner will see (home, unit card, window view, district, tour, stock, phone) are finished and attractive, but three secondary view states are visibly broken (fixes 1-3). They are small, contained changes and should be made before the first live demo; none of them changes the scores enough to fall below the bar, and none touches data truth.

## 4. Would an apartment owner say wow in the first 3 seconds?

**Yes.** At night the sweep and the lit tower are a real moment, and by day the tower is now unmistakably glass and the largest thing on screen on both desktop and phone; the day frame earns a quieter 'this is serious' rather than a gasp.

## 5. Status of round-2 fixes

| R2 # | Fix | Status | Evidence |
|---|---|---|---|
| 1 | Mobile tower size / control chrome | Resolved for size (67 % of viewport, fills the free band); chrome 120 px, still 16 px over budget | `m400_day_snap0.png`, `_notes_m1.json` |
| 2 | Day hero: flat grey top third, city vs ground | Resolved for the tower; city separation improved, still uniform beige | `_crop_tower_top.png`, `w1440_home_day.png` |
| 3 | 861-1000 px dock clipping, tower 48 % | Resolved: mobile shell up to 1000 px, dock 560/560, tower 76 % | `w900_home_day.png`, `w900_home_night.png` |
| 4 | Colour-mode select truncation | Resolved: all 7 options fit in RU and EN at 360-1440 | `mode_view_day.png`, `mode_ppsf_night.png`, `m400_day_mode_view.png` |
| 5 | HUD chip over legend at the top of the rail | Resolved at the top (hud top 224 vs lens bottom 208); the same collision now exists at the bottom against dock and caveat | `spire_hud_day.png`, `hud_low_day.png` |
| 6 | Scene labels through sheet / panel | Resolved: no label rect under the sheet in any measured state | `m400_day_snap1.png`, `mland_unit_day.png` |
| 7 | Night Dubai zoom beam | Resolved on desktop; weak and unlabelled on phones | `dubai_night.png`, `m400_night_dubai.png` |
| 8 | Mobile tour card | Mostly resolved: 196 px card, sources collapsed, rail hidden, one-line buttons; 'Exit' clipped at 360, last text line sliced | `m400_day_tour.png`, `m360_day_tour.png` |
| 9 | 'Whole tower' active pill, detached compass | Resolved | `after_reset_day.png` (class `btn mom`), `w1100_home_day.png` |
| 10 | Duplicate source links | Resolved ('burjkhalifa.ae [1] [2]') | `tour_1_day.png`, `unit_7802_day.png` |
| 11 | Mixed languages, OSM typos in caps | Resolved: 'источник, англ.' tag, generic nouns translated, school names title-cased and truncated | `tour_1_day.png`, `unit_7802_mid_day.png`, `tab_near_day.png` |
| 12 | Peek date ellipsis, night lake | Peek resolved (full date at 400 and 360); night lake unchanged | `m360_day_unit_snap0.png`, `podium_close_night.png` |

Owner complaints (FEEDBACK.md): 1 resolved, `#panX` is a 70 px control in the dock row, well away from the legend, zero intersections at 400 and 360 in every state measured; 2 resolved, view buttons are one 28 px row.

## 6. Prioritised fix list

| # | Severity | What | Where | Change |
|---|---|---|---|---|
| 1 | major | Top view with the floor section switched off renders an empty screen (only the selected cell outline on flat fog colour). | bugB_2_top_sliceoff_day.png, bugB_2_top_sliceoff_night.png; path: select 7802 -> #btop -> #bslice. state.slice=false while #btop.on | In top view keep the slice forced on (disable #bslice with aria-disabled and the underlined state while #btop.on), or on slice-off raise the camera above the crown (y >= 900 m, near plane 5 m) so the whole tower is seen from above. Never leave a frame with no geometry. |
| 2 | major | Top view from the home state shows the district plan but no tower: the hero is missing where the 'BURJ KHALIFA' label points. | top_nosel_day.png; #btop with no selection, state.slice=false | With no selection, place the top-view camera at y >= 1000 m looking down so the Y-shaped plan of the tower is drawn (or auto-slice at level 1 and outline the footprint in champagne 2 px). Tower footprint must cover >= 60 px at 1440. |
| 3 | major | Altitude HUD chip covers the dock's first button and the caveat line when the rail thumb is in the bottom ~12 % (levels G-12). Top end was clamped in this round, bottom end was not. | hud_low_day.png, _sheet_close.png row 3; #hud rect 86,776-316,892 vs .dock 237,787-857,833 and .hint 232,865-862,890 at 1440x900 | Clamp #hud bottom to dock.top - 8 px (<= 779 px at 1440x900) the same way the top is clamped to legend.bottom + 8; also cap its width so right edge <= dock.left - 8 (229 px) when the vertical clamp cannot be met. |
| 4 | major | Dragging the altitude rail to the podium puts neighbouring towers between camera and tower; when zoomed in the camera ends up inside a building (full-screen window wall by day, floating window quads by night). | hud_low_day.png, podium_close_day.png, podium_close_night.png (_sheet_close.png row 3) | When the rail target is below 120 m, orbit to the tour's step-1 azimuth (lake side, the pose used in tour_1_day.png) or fade any city mesh intersecting the camera-target segment to 15 % opacity; clamp camera distance so it never enters a building AABB (min 40 m clearance). |
| 5 | major | A saved stock unit gets no pin or champagne highlight on the tower until the colour mode is switched to 'My stock', although the Stock tab promises 'the unit lights up... a pin appears above it'. The sample pin shows in any mode, the real one does not. | stock_added_scene.png, stock_added_tab.png vs stock_mine_filter.png; showcase(): pins only if state.mode==='stock' | Draw real pins whenever state.tab==='stock' as well (same condition already used for the sample pin), and after a successful 'Add to stock' switch #mode to 'stock' once, with the pin visible above the unit. |
| 6 | polish | Mobile dock hides Window view, District and Tour behind a horizontal scroll with only a fade as affordance; at 360 px the tour card's 'Exit' button is cut by the card edge and a text line is sliced by the sticky nav. | m400_day_snap0.png (dockfit 536 vs 284), m360_day_tour.png (.tnav scrollWidth 344 vs 326, 'Выйти' right edge 361 > card 344), m400_day_tour.png | Dock <= 430 px: font 11 -> 10.5 px, padding 0 8px, and move #panX behind a 28 px 'shift' icon toggle so at least 4 buttons fit; put 'Tour' first after 'Whole tower'. Tour nav at <= 380 px: drop 'Back' label to a 28 px chevron, gap 4 px. Tour card max-height 196 -> 224 px or line-clamp the body to whole lines. |
| 7 | polish | Mobile top chrome is 120 px (header 84 + lens 37) against the 104 px rubric budget; at the 52dvh sheet the camera is not re-framed and the spire is hidden behind the header. | m400_day_snap0.png (.bar 8-92, .lens 91-128), m400_day_snap1.png (towerBox top -40) | Header rows: reduce bar padding 8 -> 6 px and search height 36 -> 32 px (bar 84 -> 72 px); lens row 37 -> 32 px. On setSnap(1) with no selection re-fit the tower to the free band between .lens bottom and sheet top (target top >= 136 px). |
| 8 | polish | Whole-Dubai zoom on phones has no 'BURJ KHALIFA' label and the night beam is 1 px, so the tower is not findable; desktop is fine. | m400_day_dubai.png, m400_night_dubai.png (_sheet_m400_zoom.png) vs dubai_night.png | Give the tower label top priority in label placement at <= 430 px (drop a district name first) and keep the beam >= 2 px with the 24 px base glow at devicePixelRatio 1. |
| 9 | polish | At 1001-1240 px the narrower side panel wraps the action row ('Copy link' drops to a second line) and '2,036 sq ft' breaks across two lines. | w1100_unit_night.png (_sheet_widths.png, top right) | In the 1001-1240 px block: .acts .btn padding 7px 10px and font 11 px; tiles value font 16 -> 14 px with white-space:nowrap. |
| 10 | polish | Native-looking controls remain inside the panel: status select and number field in the stock form, wing selects on the Data tab; night podium water is a flat navy sheet with a dot grid. | stock_added_card.png / unit_7802_mid_day.png (form), tab_src_bottom_day.png, podium_close_night.png, armani_905_night.png | Style these selects with the same .field pill (appearance:none, custom chevron, 44 px, radius 8) used for #mode. Night lake: #10303C base, remove the dot grid, add 6 % champagne specular noise. |

## 7. Good — do not touch

- Night rest frame, intro sweep with the real-value counter, crown halo, warm band shader.
- Day glass shader as it now stands: gradient to the spire base, floor lines, mullions, dark mechanical bands.
- Unit card structure, tiles with evidence labels, em dash for missing values, own-stock price block, compare table and joining line.
- Caveat pill in both its long and short forms; window-view reconstruction chip and bearing strip.
- Stock flow: labelled sample pin, save, persistence across reload, clean removal back to the pitch state.
- Mobile layout: slider in the dock row, one-line legend, opaque full sheet, peek line, landscape with the 'Lens' pill.
- Tablet shell at 861-1000 px; theme following the sky; Data tab QA table and 'what the model does not contain'.
- Source link de-duplication, 'источник, англ.' tags, zero console errors.
