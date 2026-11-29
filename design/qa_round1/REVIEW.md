# Only Burj — independent QA, round 1

Build reviewed: `site/_preview.html` (rebuilt from `index.src.html` on 2026-11-29), standard set `design/shots_dev2/`, plus 80 own captures in this folder. Test browser is SwiftShader (tier 0); tier 2 was forced once with `#fx=2`. Frame rate was not judged.

## 1. Scores

| # | Criterion | Score | Evidence |
|---|---|---|---|
| 1 | First-impression impact | 7 | `shots_dev2/01_home_day.png`: tower is ~90 px wide in a 1440 px frame and panels cover ~45 % of it; day tower is the same value as the beige city. Night (`10_home_night_en.png`, `fx2_night.png`) is clearly stronger but the top third is dead. |
| 2 | Tower beauty, day | 6 | `_crop_day_tower.png`: at rest distance floor lines and fins alias into grey-beige speckle; no sky-reflection gradient, tone (179,173,155) sits next to city (147,136,119). Close-up (`slice.png`, `office_unit.png`) is good glass and steel. |
| 3 | Tower beauty, night | 7 | `_crop_fx2_top.png`, `lightui_nightscene.png`: warm bands and dark mechanical bands work; everything above ~level 154 is a flat grey unlit stub, crown glow is a 40 px blue-white dot on the needle tip, detached from the tower. |
| 4 | City believability | 7 | Haze, fog, sea and night windows are convincing (`01`, `10`, `tween_mid.png`). `06_dubai.png` / `dubai_night.png`: tower cannot be found at city zoom, "TRADE CENTRE" collides with the Gevora leader and a 36-character label; day facades show moiré speckle; `03_floor_top.png` sits on a blurred brown blob. |
| 5 | UI polish | 7 | One coherent glass system. But: ivory panels on a night scene (`lightui_nightscene.png`), caveat line printed bare over geometry (`slice.png`, `window_en.png`), rail thumb strikes through "400" in every shot, dock clipped at 1100 px (`w1100_home.png`), two or three dock pills lit at once (`top_night.png`). |
| 6 | Card hierarchy | 9 | `02_unit_card.png`, `armani_unit.png`, `office_unit.png`: number, type, three tiles, price read in order; em dash where no sale; caveats quiet and present. |
| 7 | Mobile | 6 | `13_mobile_home.png` is good, no overlaps, no horizontal scroll (rects measured at 400 and 360). `m_snap_a.png`: at the 92dvh snap the header and lens bar show through the sheet and the search field is sliced. `m_landscape.png`: no scene left at 844 × 390. Caveat line is `display:none` on mobile. |
| 8 | Motion quality | 8 | Intro ends at 3.2 s, skip on pointer verified, counter uses real values (`intro_night_t1_3.png`: 1,033 units / 380 m / level 105); reduced motion gives finished page; hover pill present. Tween smoothness not verifiable in software GL. |
| 9 | Honesty of data | 7 | Desktop is exemplary (computed / interpolated / reconstruction / candidates all present, sample pin labelled, no fake listings). But "Lighting is decorative" and "heights partly estimated" vanish on mobile (`15_mobile_night_en.png`, CSS line 293), are ellipsised at ≤ 1100 px (`w1100_home.png`, `w900_night.png`), and window view has no on-scene "reconstruction, not a photograph" mark (`window_en.png`). |
| 10 | Brand fit | 8 | Wordmark, palette, Montserrat 800 caps, exactly one Playfair phrase (verified in DOM), calm tone in both languages. Light-ivory UI over the night scene and the green/red/yellow view-mode palette (`mode_view.png`) pull off-brand. |

## 2. Average and minimum

Average **7.2**. Minimum **6** (tower day; mobile).

## 3. VERDICT: REJECT

Needs ≥ 8.5 average and nothing below 7. Three criteria block: tower day (6), mobile (6), and the average itself.

## 4. Would an apartment owner say wow in the first 3 seconds?

**Night: nearly. Day: no.** The night intro sweep is a real moment, but the day rest state shows a thin grey-beige column the same tone as the city, squeezed between two panels, and the night tower loses its top third to a grey stub.

## 5. Fix list (by impact on the wow)

| # | Severity | What is wrong | Where | Expected change |
|---|---|---|---|---|
| 1 | blocker | Day tower reads as speckled grey-beige, not glass; indistinguishable in value from the city. | `01_home_day.png`, `_crop_day_tower.png`; tower shader | Fade spandrel and fin contrast to 0 between 700 m and 1400 m camera distance (spandrel multiply 0.55 → 0.9, fins 6 % → 0). In zone mode drop `uTint` to 0.12 and add a vertical sky gradient to glass: #8FB1CC at top → #C9D6DC at base, plus the 0.35 fresnel. Target: tower mean luminance at least 25 % away from adjacent city buildings, hue visibly blue-steel. |
| 2 | blocker | Night tower's top third (above ~level 154, including spire) is flat unlit grey; crown glow is a tiny dot. | `_crop_fx2_top.png`, `10_home_night_en.png` | Give mechanical/broadcast/spire levels a thin emissive line per level (#F5F1EA × 0.35, band `aV` 0.45–0.55), spire emissive #F5F1EA × 0.5 along full length, body #1A222C not grey; halo 60 m → 140 m radius, colour #F5E6CC, opacity 0.45, centred 20 m below the tip. Still labelled decorative. |
| 3 | blocker | Tower is too small at rest; panels own the frame. | `01`, `10`; `REST`, `frameView`, `#side` | Rest pose must give the tower ≥ 78 % of viewport height and centre it in the free area between lens bar and side panel. Home (no selection) side panel: auto height ending after the six stat tiles (≈ 400 px), rest behind a "More" row. |
| 4 | blocker | Mobile 92dvh sheet: header, search and lens bar show through and are sliced by the sheet edge. | `m_snap_a.png`, `m_snap2_scrolled.png`; `.side[data-snap="2"]` | At snap 2 use opaque `var(--surface)` (no glass), and fade `.bar-l`, `.bar-r`, `.lens` to opacity 0 / `visibility:hidden` over 240 ms; or cap sheet top at header bottom + 8 px. |
| 5 | blocker | Caveats "Lighting is decorative" and "building heights partly estimated" are hidden on mobile and ellipsised at ≤ 1100 px. | `15_mobile_night_en.png`, `w1100_home.png`, `w900_night.png`; `.hint` (CSS 129, 293) | Never `display:none`, never ellipsis. Mobile: one 10 px line inside the dock wrapper under `#panX`, wrapping to two lines. Desktop: allow wrap, `max-width` = dock width. |
| 6 | major | Light OS theme + night scene gives ivory panels glaring over a dark city. | `lightui_nightscene.png`, `window_night.png`, `top_night.png` | When sky is night (manual or auto) set `data-theme="dark"` on `:root`, and `light` for day, unless the viewer has chosen a theme explicitly. |
| 7 | major | Caveat line is bare 11 px ink text over roads and buildings; contrast falls below 4.5:1 over mid-tones. | `slice.png`, `window_en.png`, `office_unit.png`; `.hint` | Put it on a glass pill: 4 px × 10 px padding, radius 999, same glass token, colour `--muted`; or dock it inside the dock panel as a second row. |
| 8 | major | At whole-Dubai zoom the tower is invisible and unlabelled; labels collide. | `06_dubai.png`, `dubai_night.png` | Beyond 2.4 km show a 1 px champagne beam (#C9B08A, 0.6) 1.5 × tower height plus a priority-0 label "BURJ KHALIFA"; cap label length at 22 characters with ellipsis; enforce the 8 px collision pad between area names and named towers (TRADE CENTRE vs GEVORA HOTEL currently touch). |
| 9 | major | Dock clips at 1100 px ("Район · Дуб", Tour hidden under the compass) and shows three buttons at 900 px. | `w1100_home.png`, `w900_night.png`; `.stagebtns` | Between 861 and 1240 px: button padding 14 → 9 px, font 12 → 11 px, compass moved out to the right of the dock; if still short, right-edge 24 px fade mask so the scroll is legible. Side panel 400 → 340 px below 1240 px. |
| 10 | major | Window view has no in-scene reconstruction mark and no bearing strip; still beige boxes on beige. | `04_window_view.png`, `window_en.png`, `window_night.png` | Chip top-centre while in window mode: "Reconstruction from OSM massing, not a photograph · facing SE". Add the horizon bearing strip from spec 7.4 (at least Fountain, Opera, Sea, DIFC with distance). |
| 11 | major | Phone landscape leaves no scene. | `m_landscape.png` | For `max-height: 480px`: header one row (wordmark + search + toggles, 52 px), lens bar collapsed to one "Lens" pill, sheet peek 64 px. Scene height ≥ 55 % of viewport. |
| 12 | polish | Altitude-rail thumb strikes through the "400" tick label at rest in every shot. | all desktop shots; `#panY` thumb, `#railScale` | Thumb spans only the bar (x 52–64 px), not the label column; or hide the tick label within ±10 px of the thumb. |
| 13 | polish | Day city facades and far tower show moiré speckle from the window-grid pattern. | `w1100_home.png`, `01_home_day.png` | Fade the day facade grid to 0 beyond 900 m camera distance; keep only the vertical gradient there. |
| 14 | polish | Dock active states pile up (Floor section + Window view + District all tinted); "Whole tower" stays lit after reset as if it were a mode. | `top_night.png`, `mode_ppsf.png` | Exactly one camera-mode pill active; Floor section is an independent toggle with a distinct treatment (champagne 2 px underline); Whole tower never holds an active state. |
| 15 | polish | Legend swatches vanish against the panel (Sky lobby / Observation on ivory; Hotel / Technical on graphite). `build/i18n.py` reports one untranslated literal "Переключить на русский". Top view sits on a muddy brown blob at night. | `01`, `darkui_dayscene_unit.png`, `top_night.png` | Swatch border 1 px `color-mix(var(--ink) 25%, transparent)`; wrap the literal in `B()`; in top view set contact-shadow opacity to 0 and dim lower-level roofs to #2A2C30 night / #D8D0C2 day. |

## 6. Genuinely good — do not touch

- Unit card structure and typography (`02_unit_card.png`, `armani_unit.png`): the 48 px number, three tiles with evidence labels, price block with em dash for missing sale, quiet caveats.
- The intro concept and its counter driven by real registry values; skip rules; reduced-motion path.
- Night city: hash-fixed window grids, glowing arterials, metro line, fog (`10`, `tween_mid.png`).
- Day atmosphere: sky dome, haze band, sea and Palm coastline (`01`, `panel_collapsed.png`).
- Tour captions with verbatim data, confidence and source links (`tour_1.png`, `m_tour.png`).
- Altitude-rail HUD chip (`rail_drag.png`), compare table with joining line, copy-link message that says exactly what is shared.
- Stock flow: labelled sample pin and owner pitch in the empty state, real pin with AED and USD after saving, clean removal (`stock_empty.png`, `stock_added_whole.png`, `stock_removed.png`).
- Mobile home layout at 400 and 360 px: no overlaps between `#panX`, `#panY`, `#legend`, dock (owner complaint 1 and 2 are fixed).
- Wordmark, single Playfair phrase, DOM labels without boxes, compass rose.
- Zero console errors across the whole pass.
