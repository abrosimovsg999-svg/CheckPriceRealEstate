# Only Burj — redesign specification (v10)

For a senior front-end / three.js r128 developer. Source of truth is `site/index.src.html`; everything in `design/BRIEF.md` still binds (data truth, ids, `B(ru,en)` for new strings, single file, allowed CDNs, light/dark tokens). This document specifies look, motion and order of work. It contains no production code.

## 1. Verdict on the current build

It is an honest data tool wearing a 2012 GIS skin. Nothing in the first three seconds says "the most famous tower on earth".

| What kills the wow | Where |
|---|---|
| The tower is a striped beige sausage: matte Phong, eight unrelated zone hues (brown, navy, green, brick), no glass, no light, no silhouette. It reads smaller and cheaper than the grey boxes around it. | `01_home_day`, `09_beds_mode` |
| Night is the weakest shot, and it should be the hero. `MeshBasicMaterial` makes the tower a flat cream cut-out; the city is mustard translucent slabs; roads are orange wire. | `10_home_night_en`, `11_unit_night_en`, `12_district_night` |
| Flat sky colour, hard horizon line, no haze, no sun, no depth. Sea is one flat teal polygon. | `01`, `05`, `06` |
| Label spam: 15+ white boxes fighting the tower, schools at the same weight as Dubai Mall, giant orphan compass letters ("3", "Ю", "B", "W", "N") that look like bugs. Labels overlap each other and the legend. | `01`, `05`, `06`, `12` |
| The 3D is boxed in a 1020 px window between a form-toolbar and a 420 px spreadsheet. Native selects, five identical white buttons, two raw range inputs, a hint paragraph colliding with the "Dubai Mall" label and the legend. | `01`, `07`, `08` |
| The brand is absent: the header says "BURJ KHALIFA", no wordmark, no serif accent, no champagne. | all |
| The unit card is a `dl` dump. "7802" is 24 px; the first thing under it is parking bay numbers. Price is not in the first screen. Selected cell is a small white blob. | `02`, `11` |
| Top view renders blown-out white/yellow blobs; window view is beige boxes on beige ground. | `03`, `04` |
| Mobile: 185 px of form controls before any 3D; legend covers the tower's base and overlaps the pan slider; tabs clip ("PROPERTY" cut). | `13`, `14`, `15` |

## 2. Concept

**"The tower, door by door."** Burj Khalifa is shown as what the broker actually sells: a column of glass made of 1,075 registered units, each one a cell you can touch. The single bold move is **the tower as the only luminous object on the page**: a full-bleed scene in which a steel-and-glass tower lights up floor by floor from podium to crown, each light being a real registry cell. Everything else is deliberately quiet: a monochrome warm city, graphite/ivory glass panels, one champagne accent, one serif phrase. No second spectacle anywhere.

## 3. First 5 seconds

The rest state is drawn first; the intro only animates uniforms and the camera toward it.

| t (s) | Scene | Interface |
|---|---|---|
| 0.0 | Sky dome and fogged city visible at once. Tower present as a dark steel silhouette (`uReveal=0`). Camera low and close: position (420, 90, 620), target (0, 260, 0), FOV 32. | Wordmark "ONLY BURJ" only, centred low-left; panels hidden (opacity 0, translateY 12 px). |
| 0.2–2.6 | `uReveal` sweeps 0 → 828 m: a 6 m champagne line (#C9B08A) climbs the facade; below it cells take their glass/night-glow state. Camera cranes up and back to the rest pose (900, 560, 1330) / target (0, 395, 0), ease `cubic-bezier(.16,1,.3,1)`. | Counter beside the tower, tabular numerals: units 0 → `meta.units_total`, metres 0 → `meta.top_m`, level label from the level under the sweep line. Real values only. |
| 2.6–3.2 | Crown halo fades in (0.5 s). Slow auto-orbit starts at 0.35°/s (high tier only), stops on first input. | Serif line fades in under wordmark: `B("Башня — дверь за дверью.","The tower, door by door.")`. Panels stagger in: header 0 ms, dock 80 ms, side panel 160 ms. |
| 3.2+ | At rest. Render-on-demand resumes when orbit stops. | One coach line in the dock for 6 s: `B("Нажмите на любой этаж","Tap any floor")`. |

Rules: any pointer/key/wheel input jumps to the rest state instantly. With `prefers-reduced-motion`, `navigator.webdriver`, `#intro=0`, or a deep link with `u=`, skip straight to rest (no sweep, no orbit, panels shown). Intro plays once per session (`sessionStorage`, in try/catch). `window.__bk.ready` must be true only at rest so `shots.js`/e2e capture the finished state.

## 4. The tower

Keep `buildCells` / `prism` / one merged `BufferGeometry` / `triCell` picking exactly as is. Add per-vertex attributes written in `buildMesh`: `aCell` (cell index), `aV` (0 at cell bottom → 1 top), `aS` (arc length along plate path, metres, from `pts[].s`), `aGlow` (see night), `aFace` (1 = outer wall, 0 = slab/top/end caps).

**Material (tier 2/1):** one `MeshStandardMaterial({vertexColors:true, metalness:.35, roughness:.28, envMapIntensity:1.15, side:DoubleSide, clippingPlanes})` patched with `onBeforeCompile`. Environment: render the sky dome through `PMREMGenerator.fromScene` once per day/night switch (fake but coherent reflections, no external image). **Tier 0 fallback:** current `MeshPhongMaterial` (shininess 90, specular #8A8F96) with the same patch minus envMap.

Shader patch, on outer walls only (`aFace=1`):

| Feature | Value |
|---|---|
| Base glass | `mix(glassBase, vertexColor, uTint)`; glassBase day #AEBFC9, night #1A222C. `uTint` = 0.30 in `zone` mode, 0.90 in every analytic mode (beds, stock, market, ppsf, view, cand) so cells match legend swatches. |
| Zone palette (re-toned, same categories) | residence #C9B08A, Armani residences #6B4F3A, hotel #4A3A2E, corporate #7D8C99, sky lobby #E6DCCB, observation #F5F1EA, mechanical #3A3C40, broadcast #8E9296. Remove green and brick. |
| Floor line | spandrel band where `aV>0.86`: multiply 0.55 (steel #2B2F35 look). Keep the existing 0.4 m gap. |
| Mullions / fins | every 1.5 m of `aS`: 6 % darkening + 10 % spec boost, faded out beyond 600 m camera distance (uniform) to avoid moiré. |
| Fresnel rim | `pow(1-dot(N,V),3)`; day adds sky #DCE6EE × 0.35, night adds #C9B08A × 0.22. |
| Vertical light | multiply by `mix(0.82,1.0,height/828)` so the base sits and the top lifts. |
| Remove | the alternating `multiplyScalar(0.88)` checkerboard in `paint()`; cells are separated by fins instead. |

**Silhouette and spire.** Setbacks stay data-driven. If the top cell ends below `meta.top_m`, add one non-pickable tapered needle (radius 1.4 → 0.15 m, steel #B9BDC2) up to `top_m`. Under the tower: a radial contact-shadow decal, radius 160 m, #111111 at 0.28 (day) / 0.5 (night). No shadow maps.

**Night.** Window band (`aV` 0.12–0.80) gets emissive #FFD9A6 × `aGlow` × 0.9. `aGlow`: 1.0 for cells with a registry unit, 0.35 for hotel/observation/lobby levels, 0 for mechanical (thin #7D8C99 line at 0.25 instead). Per-cell deterministic variation 0.8–1.0 from `aCell` hash, uniform within a cell, never random on/off, so nobody reads it as occupancy. Crown: additive sprite halo at `top_m`, #F5F1EA, opacity 0.6, 60 m; spire emissive line #F5F1EA × 0.5. Add to the scene hint: `B("Подсветка декоративная","Lighting is decorative")`.

**Bloom.** Tier 2: `EffectComposer` + `UnrealBloomPass(strength 0.55 night / 0.12 day, radius 0.6, threshold 0.82)` on a `WebGLMultisampleRenderTarget` (WebGL2) at half resolution for the bloom chain. `outputEncoding = sRGBEncoding`, `toneMapping = NoToneMapping` (legend fidelity). Tier 1/0: no composer; fake glow with the crown sprite plus a 1.5 %-scaled additive back-face shell of the tower at 0.10 opacity.

**States** (uniforms, no geometry rebuild): hover `uHover` = cell id → +18 % brightness and full rim, 80 ms; tooltip becomes a graphite pill. Selected `uSel` → cell emissive #F5F1EA × 1.0 day and night, 2 px champagne `LineSegments` outline (existing `markSel`), a thin champagne ring around the whole level plate, all other cells dimmed to 0.6 (`uDim`, 240 ms). Filter (`#fbeds`) dims non-matches to 0.25 instead of recolouring them grey.

## 5. The city

| Layer | Day | Night |
|---|---|---|
| Sky dome (inverted sphere, 3-stop `ShaderMaterial`, radius 100 km, depthWrite off) | zenith #7FA3C4, mid #C4D6E2, horizon #EFE6D8 | zenith #05070D, mid #0E1524, horizon #2A2430 |
| Sun / moon | disc + 12° halo #FFF1D6, elevation 28°, azimuth from existing auto-time logic | no moon; 600 `Points` stars #F5F1EA, opacity 0.5, above 15° only (tier ≥1) |
| Fog (`THREE.Fog`, horizon colour) | near = 1.2 × camera distance, far = 6 × distance + 6000 | same, colour #141722 |
| Ground | #E7DFD1 | #0F1216 |
| Sea | #6F9BAE with a second lighter band toward horizon via fog; no Water.js | #0A1822 |
| Lake / fountain water | #8FB3BF | #10303C, plus faint champagne spec |
| Parks / golf | #B9C2A0 / #AEBB92 (desaturated) | #131C16 |
| Sand | #E3D3AC | #25221A |
| Buildings near (< `rings_m[0]`) | vertex gradient baked at build: base #B9AE9D → top #DDD4C5, ±4 % per-building tone jitter, Lambert | body #161B23, procedural window grid in fragment shader (world-space, 3.3 m × 2.5 m), 35 % of bays lit #E8C88F × 0.6, hash-fixed |
| Buildings far | single flat tone #CFC6B6, fogged, no detail | #12161D, 12 % lit bays, no grid beyond 4 km |
| Estimated-height buildings (`b.e`) | keep visibly different: opacity 0.55, no gradient | opacity 0.55, never lit |
| Roads k=0..3 | #B8AE9F at 0.25 / 0.4 / 0.6 / 0.85 | k≥2 only glow: #D9A85E at 0.55 / 0.9; k<2 #3A342B at 0.4 |
| Metro | #8C3A36, 1 px, stations as 6 px discs | #E0615C, bloom-eligible |

**Labels.** Replace sprite labels with a DOM layer `#labels` (absolute, `pointer-events:none`) positioned by projecting on camera change. Style: no box; 11 px Montserrat 700 uppercase, letter-spacing .08em, ink colour with 1 px surface-colour text halo, a 1 px × 18 px leader down to the anchor. Greedy placement by priority with 8 px collision padding; losers hide (opacity 0, 160 ms).

| Priority | Items | Visible when | Max on screen (desktop / mobile) |
|---|---|---|---|
| 1 | Dubai Mall, Dubai Fountain, Dubai Opera, sea distance (`far`) | always under 9 km | 4 / 3 |
| 2 | nearest metro station, named towers in `labels` (near) | distance < 2.4 km | +4 / +2 |
| 3 | `areas` (district names) | distance > 2.4 km | 6 / 4 |
| 4 | other metro, schools | only while the Nearby tab is open, or its row is hovered | +6 / +3 |

Delete the world-space compass letters; add a 44 px compass rose (inline SVG, rotates with camera azimuth) in the dock.

## 6. Interface shell

Full-bleed canvas: `#stage` fills the viewport; everything else floats on it. All ids from the brief stay in the DOM and stay interactive.

**Desktop (≥ 861 px)**

- **Header** (floating glass bar, top 16 px, inset `max(16px, env(safe-area-inset-*))`, height 56): wordmark "ONLY BURJ" (new element; leave the existing `<small>` literal untouched) · search pill (`#q` + `#go` inside, 240 px) · right cluster `#bsky`, `#blang` as 36 px ghost pills.
- **Lens bar** (below header, left): `#mode` and `#fbeds` as pill-styled selects with their labels; `#legend` attached directly beneath, one line, same glass.
- **Altitude rail** (left edge, full height): `#panY` restyled as a ruler; see 7.1.
- **View dock** (bottom centre): `#bslice #btop #breset #bwin #barea` as one segmented pill, 12 px labels; compass rose at its right; `#panX` as a 2 px track beneath, 240 px wide. The hint text becomes a single 11 px muted line under the dock (attribution kept).
- **Side panel** (right, 400 px, 16 px from edges, top below header): tabs (`[data-tab]`, 11 px, scrollable, no clipping) + `#pane`. Collapsible to a 48 px tab with a chevron.

**Mobile (≤ 860 px, tested at 400)**

- Canvas fixed at 100dvh. Header row 1: wordmark + `#bsky` + `#blang`. Row 2: full-width search pill. Total ≤ 104 px.
- Lens bar: `#mode` and `#fbeds` side by side (50/50) under the header; legend collapses to a single horizontally scrollable line inside the same bar (the scroll is inside the element, page width stays fixed).
- View dock: horizontally scrollable segmented pill above the sheet; `#panY` on the right edge, 60 % height; `#panX` hidden visually behind a "shift" toggle in the dock but present.
- **Bottom sheet** holds tabs + `#pane`; snaps at 112 px (peek: unit number, type, headline price), 52dvh, 92dvh. Drag handle 36 × 4 px. `body` no longer scrolls.

**Unit card (the hero object)**, order top to bottom:

1. Eyebrow tags (type, beds, "listed" state), 10 px.
2. Unit number, Montserrat 800, 48 px desktop / 40 px mobile, tabular.
3. One line: level · position · ≈ height, with "(interpolated)" kept.
4. Three fact tiles in a row: area (sq ft + m²), bedrooms (DLD), view sector with its evidence label (photo-verified / reconstruction).
5. Price block: last DLD sale (AED 20 px bold, USD 13 px muted beneath, date and AED/sq ft); listing candidates line (count and range, labelled "candidates, ±1 sq ft"); service charge (labelled "computed"). If no value exists, show an em dash, never an estimate.
6. Actions: "View from window" (`#bwin` proxy), "Compare", "Copy link".
7. Floor plan image, 12 px radius, with its match caveat directly under it.
8. Stack, parking, DLD id, sources: a quiet `dl`, 12 px.

Caveat notes lose the tinted boxes: 12 px muted text with a 2 px champagne left rule, always expanded.

**Tokens**

| Token | Value |
|---|---|
| Type scale | 10 / 11 / 12 / 14 / 16 / 20 / 28 / 48 px; headings Montserrat 800 uppercase, letter-spacing .04em (wordmark .22em, 15 px); body 500; Playfair Display Italic 18 px, used once (intro line) |
| Spacing | 4 / 8 / 12 / 16 / 24 / 32 |
| Radii | panels 14, cards and images 10, inputs 8, pills 999, tags 4. Tables and tiles have no card borders. |
| Glass | `background: color-mix(in srgb, var(--surface) 78%, transparent)`; `backdrop-filter: blur(18px) saturate(1.2)`; 1 px `color-mix(var(--ink) 10%, transparent)` border; fallback 94 % opaque when `backdrop-filter` unsupported or tier 0 |
| Shadow | panels `0 12px 40px rgba(17,17,17,.18)`; nothing else has a shadow |
| Accent | champagne #C9B08A for selection, active states, focus ring; mocha only for the primary button |
| Motion | 120 ms hover, 240 ms state, 480 ms panel/sheet, 900–1400 ms camera; UI ease `cubic-bezier(.2,.8,.2,1)`, camera `cubic-bezier(.16,1,.3,1)`. All camera jumps (`fly`, `resetView`, `#barea`, `#btop`) become tweens; instant under reduced motion. |

## 7. Light gamification

| # | Mechanic | What it does | Data used | Why it is honest | Priority |
|---|---|---|---|---|---|
| 1 | Altitude rail | `#panY` becomes a ruler with zone-coloured segments and ticks every 100 m. Dragging rides the camera up the tower; a HUD chip shows level label, ≈ metres, zone use, units on that level; the level plate gets the champagne ring. | `levels[].z0/z1/label/cat/units`, `zones[].use` | Heights carry the existing "interpolated" mark; counts are registry counts. | Must |
| 2 | Deep link | `#u=7802&m=beds&sky=night&l=en` restores unit, colour mode, sky, language; "Copy link" on the card. Plain hash, no server. | UI state only | Shares exactly what is on screen. | Must |
| 3 | Door-by-door tour | "Tour" button in the dock: 6 camera stops (Armani Hotel, Armani Residences, The Residences, sky lobby, Corporate Suites, observation/top). Each stop shows one caption from the data with its source link and confidence; next/prev/exit. | `zones[].use/notes/conf`, `venues`, `hotel`, `corporate` | Captions are verbatim data fields with source and confidence; conflicts shown when present. | Must |
| 4 | Window horizon | In window view, a bearing strip along the top marks real landmarks by direction and straight-line distance, and names the view sector. | cell facing (`facingOf`), `context.labels/far/areas` (`b`, `d`), `meta.view_fit.sectors` | Labelled "reconstruction from OSM massing, not a photograph"; photo evidence shown only where it exists. | Nice |
| 5 | View finder | Chips Sea / Fountain / Opera / Boulevard: units with listing-photo evidence for that sector light fully, with the count ("n photo-verified units"); units merely facing the sector get a hatched, 40 % tier labelled "by geometry". | `meta.view_fit.evidence`, `sectors`, existing `view` mode | Two visibly different tiers; no unit is promoted to "verified" by inference. | Nice |
| 6 | Compare two | Pin a unit, select another: two-column table (area, level, ≈ height, last DLD sale, AED/sq ft) and a thin line joining the two cells. | `units[]`, `tx` | Registry values side by side; blanks stay blank. | Nice |

No scores, badges, confetti or sound.

## 8. Showcase mode for owners and partners

Toggle "My stock" in the lens bar (maps to existing `stock` colour mode).

- **Confirmed stock** (an entry saved by the broker against a unit number via the stock form): the cell glows champagne at full strength; a 1 px vertical beam (#C9B08A, opacity 0.5, fading over 120 m) rises from it; a DOM pin shows unit number and asking price (AED, USD beneath). Click opens the unit card with a "Listed by Only Burj" eyebrow.
- **File stock with candidates only** (`stock[].cand`): no pin, no beam. Candidate cells get a hatched champagne tint and the card says "one of N candidate units, same area ±1 sq ft". Never collapse candidates into a single unit.
- **Empty state:** the owner pitch. A ghost pin on the selected unit with the line `B("Здесь может быть ваша квартира","Your apartment could be shown here")`, shown only inside the Stock tab, clearly a prompt, not a listing.
- **Partner services:** rendered only from a real `services[]` array (db capability or `tower.json`): ground disc 30 m, 60 m beam, DOM card with name, category, straight-line distance, marked "Partner". While the array is empty or absent, nothing appears in the scene; the Nearby tab shows one muted line: "Partner places appear here once added."

## 9. Performance budget

| | Tier 2 (laptop, discrete/modern iGPU) | Tier 1 (phone, weak iGPU) | Tier 0 (software GL, reduced data) |
|---|---|---|---|
| Frame time while moving | ≤ 16 ms | ≤ 33 ms | ≤ 100 ms, still correct |
| DPR cap | 2 | 1.5 | 1 |
| Draw calls | ≤ 60 | ≤ 40 | ≤ 30 |
| Triangles | ≤ 700 k | ≤ 500 k (far buildings beyond 6 km dropped) | ≤ 350 k |
| Bloom / composer | on | off (sprite glow) | off |
| PMREM env reflections | on | on | off (Phong) |
| Night window grid on city | on | near ring only | off (flat emissive 0.25) |
| Stars, auto-orbit, backdrop blur | on | stars + blur on, orbit off | all off |

Keep render-on-demand: zero frames at rest (auto-orbit is the only exception and ends on first input). Merge city geometry into ≤ 6 meshes; build `drawContext` once and switch day/night by uniforms/colours, not by rebuilding (today it disposes and rebuilds everything). DOM labels update only on camera change, max 24 nodes.

Detection: tier 0 if `WEBGL_debug_renderer_info` matches `/swiftshader|llvmpipe|software/i`; tier 1 if `(pointer:coarse)` with width < 900, or `hardwareConcurrency ≤ 4`, or `deviceMemory ≤ 4`; else tier 2. Measure 30 intro frames and drop one tier if the mean exceeds 28 ms. Override with `#fx=0|1|2`. **Screenshots run on SwiftShader, so tier 0 must already look finished**: the glass shader patch, sky dome, fog, palette, labels and layout are all tier-0 features.

## 10. Build order

Each step ends with `python3 build/i18n.py && python3 build/preview.py && node build/shots.js design/shots_<step>` and a green e2e.

1. **Sky dome + fog + new day/night palettes** (PAL table, section 5). Check `01`, `10`.
2. **Tower shader patch**: attributes, glass base, re-toned zones, floor line, fresnel, remove checkerboard. Check `01`, `02`, `09`.
3. **Night tower**: window-band emissive from real cells, crown halo, fake glow shell. Check `10`, `11`.
4. **Full-bleed shell**: floating glass header with wordmark, lens bar, view dock, side panel; delete the grid split. Check `01`, `07`, `08`.
5. **Mobile bottom sheet** and compact header. Check `13`–`15`, no horizontal scroll at 400 px.
6. **DOM label system** with priorities and collision; remove compass letters; compass rose. Check `05`, `06`, `12`.
7. **City materials**: building gradient, near/far split, night window grid, road glow, sea/lake tones, contact shadow. Check `04`, `05`, `12`.
8. **Unit card hierarchy** and calm caveats. Check `02`, `11`, `14`.
9. **Selection/hover/filter uniforms**, level ring, camera tweens.
10. **Intro sequence** with all skip rules; `__bk.ready`.
11. **Altitude rail HUD** and **deep link**.
12. **Tier 2 extras**: PMREM reflections, composer + bloom, stars, auto-orbit; tier detection.
13. **Tour**, then showcase pins/beams, then view finder, window horizon, compare.

**Do not:**

- purple or blue-violet gradients, neon cyan/magenta, orange, glow on UI text;
- emoji, icon fonts, exclamation marks, "luxury" stock phrases;
- rounded bordered cards around every block; nested cards; shadows on anything except floating panels;
- invented numbers, estimated prices, random window on/off that implies occupancy, fake listings, fake partner ads, fake reviews;
- hiding or collapsing "reconstruction / computed / estimate / interpolated" marks;
- sound, autoplay video, scroll-jacking, cursor trails, loading spinners longer than the data fetch;
- external images, HDRIs, GLTF models, libraries outside the three r128 UMD set on the allowed CDNs;
- editing existing Russian literals in place, renaming or removing listed ids, `alert`/`confirm`;
- rebuilding geometry on hover/selection/theme change; continuous rendering at rest.

## 11. Acceptance rubric for the wow reviewer

Score each 1–10 from the standard 15 screenshots plus one interactive pass. **Accept only if the average is ≥ 8.5 and no criterion is below 7.**

| # | Criterion | What a 9 looks like |
|---|---|---|
| 1 | First-impression impact | `01` and `10` could be a magazine cover: the tower dominates a full-bleed frame, reads as glass and steel, and the eye lands on it before any control. |
| 2 | Tower beauty, day | Clear glass with sky reflection gradient, visible floor lines and fins, crisp setbacks and spire; zone tones are one family; no flat beige. |
| 3 | Tower beauty, night | The tower is the brightest object: warm window bands per floor, dark mechanical bands, a crown glow; nothing looks like a cut-out. |
| 4 | City believability | Soft horizon haze, depth by fog, graded buildings, calm sea; at night lit streets and windows; at most 8 labels, none overlapping, none over the tower. |
| 5 | UI polish | Floating glass panels on one grid, one accent, consistent radii, no native-looking controls, nothing colliding in any shot. |
| 6 | Card hierarchy | In `02`/`11` the unit number, type, area and price are read in that order within two seconds; caveats are present and legible but never louder than facts. |
| 7 | Mobile | In `13`–`15` the tower fills the screen above a peeking sheet; controls take ≤ 104 px; no clipping, overlap or horizontal scroll. |
| 8 | Motion quality | Intro lands in ≤ 3.2 s and is skippable; every camera change is an eased tween; hover responds within 100 ms; reduced-motion gives a complete static page. |
| 9 | Honesty of data presentation | Every number traces to a source in the card; computed/interpolated/reconstructed marks are all still visible; decorative lighting is labelled; candidates are never shown as a confirmed unit. |
| 10 | Brand fit | "ONLY BURJ" wordmark present; graphite/ivory/mocha/champagne only; Montserrat ExtraBold caps for headings; exactly one Playfair italic phrase; calm insider tone in both languages. |
