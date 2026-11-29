---
description: Build the 3D stacking model of a building for a broker (registry units, floors, district, market, QA)
argument-hint: [building name, city]
---
Use the building-model skill to build an interactive 3D model for: $ARGUMENTS

If no building was named, ask which building and city, and whether the broker has files to share (unit lists, plans, stock, listing links). Then follow the skill's steps in order and finish with its quality-control step and hand-over summary. Never invent a value: every figure needs a source or a "computed"/"reconstruction" label.
