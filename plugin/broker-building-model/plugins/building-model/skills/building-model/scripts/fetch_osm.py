#!/usr/bin/env python3
"""Download OpenStreetMap data around a point (official OSM API, no key needed).

  python3 fetch_osm.py --lat 25.1972 --lon 55.2744 --radius 900 --out work/map.json

The OSM API limits one request to 50,000 nodes; if the area is too dense the script
retries with a smaller radius and says so. Data (c) OpenStreetMap contributors, ODbL.
"""
import argparse, json, math, os, sys, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--lat", type=float, required=True)
ap.add_argument("--lon", type=float, required=True)
ap.add_argument("--radius", type=float, default=900, help="metres")
ap.add_argument("--out", required=True)
a = ap.parse_args()

r = a.radius
while r >= 150:
    dlat = r / 110574.0
    dlon = r / (111320.0 * math.cos(math.radians(a.lat)))
    url = "https://api.openstreetmap.org/api/0.6/map.json?bbox=%.6f,%.6f,%.6f,%.6f" % (a.lon - dlon, a.lat - dlat, a.lon + dlon, a.lat + dlat)
    req = urllib.request.Request(url, headers={"User-Agent": "building-model-skill/1.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
        json.loads(data)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "wb") as f:
            f.write(data)
        print("saved %s (%d bytes), radius %d m" % (a.out, len(data), r))
        sys.exit(0)
    except Exception as e:  # too many nodes (HTTP 400) or network trouble
        print("radius %d m failed: %s" % (r, e), file=sys.stderr)
        r = int(r * 0.7)
print("could not download OSM data; report this to the user, do not invent the district layer", file=sys.stderr)
sys.exit(1)
