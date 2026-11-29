# Finding where each unit sits on the floor

## Reading a key plan
A key plan is a small whole-floor drawing on a unit sheet with one unit shaded. From it record: every unit number and where it sits, the order of numbers around the plate (clockwise or not), and the north arrow. Convert the arrow to a compass bearing for the drawing's "up" direction and check it against the OpenStreetMap footprint (wing or corner bearings should agree within a few degrees). Without a north arrow the key plan still fixes the ORDER; the rotation then needs other evidence.

A unit sheet without a key plan (most broker galleries) gives the unit's shape and area, not its position.

## When there is no plate: reconstruct and score
1. **Groups from the register.** List areas by position for several floors. Repeating runs (the same sequence of areas three times) show how positions group by wing/side. Floors where the unit count drops mark setbacks.
2. **Photo evidence.** For listings whose unit number is known, look at photos taken through windows and name a landmark only when you are sure (a lake, a stadium, a distinctive tower). Ignore drone shots, renders and photos of other buildings. Write one row per observation in `work/view_evidence.csv`.
3. **Score.** `python3 scripts/view_fit.py site/model.json site/context.json work/view_evidence.csv --from A --to B` for each floor zone. Report the best score and the runner-up.
4. **Independent check.** Listings without unit numbers whose area matches only one or two position stacks give extra observations that were not used to choose the hypothesis.
5. **Write it down** in `config.json → layout[].evidence`, including what does not fit.

Do this per floor zone: numbering can start at a different corner in each zone (different lift lobbies).

## What photos cannot do
- Broker text ("fountain view") is wrong often enough to be useless as evidence on its own.
- A sector of ±45–50° is the realistic precision; cell boundaries inside a side stay approximate.
- A handful of observations is weak. Under ~10 per zone, say "weakly supported".
