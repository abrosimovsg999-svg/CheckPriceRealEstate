# Where unit registries come from

Always look for the official register first; write down the dataset name, URL, snapshot date and licence.

| Place | Official source | Notes |
|---|---|---|
| Dubai | Dubai Land Department open data on Dubai Pulse: `dld_units-open` (Units.csv), `dld_transactions-open`, `dld_buildings-open`; service charges from the DLD Service Charge Index (Mollak). | Units.csv has unit number, floor, rooms, actual area (sq m), parking, building number, project id. Filter by `project_id` / `building_number`, not by name: DLD "area" names can equal a tower's name. The file is very large — download once, filter to the project. Mirrors exist on GitHub / Hugging Face; verify a mirror against DLD's own transaction gateway before trusting it. |
| Abu Dhabi | DMT / Dari open data | Coverage of unit numbers varies. |
| UK | HM Land Registry Price Paid Data + EPC register | Flats appear by address; floor area from EPC. |
| USA | County assessor / recorder; NYC ACRIS + PLUTO; condo declarations list units and areas | Varies by county. |
| Singapore | URA REALIS (transactions with floor range), HDB resale data | Exact unit numbers are masked to floor bands. |
| EU | National cadastres (e.g. Spain Catastro, France DVF + cadastre) | Unit-level detail varies. |
| No open register | The broker's own inventory, the developer's price list, owners' association lists | Mark every unit `source=broker` and say on the Sources tab that the list is not an official register. |

Checks that have caught real errors:
- The same building name used for a district and for an annex next door.
- Unit numbers repeated across two buildings on one plot.
- A marketing brochure with almost the same name describing a neighbouring project.
- A unit merged from two: the register shows one large unit, older exports show two.
- Areas mixing sq m and sq ft inside one export.

Portals (listings): respect blocks. If a site refuses automated access, stop and tell the broker what they can export themselves. Listing pages rarely show unit numbers; match by bedrooms + area and present candidates as candidates.
