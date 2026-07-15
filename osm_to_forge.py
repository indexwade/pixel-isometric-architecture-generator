#!/usr/bin/env python
"""Close the loop: real OSM plots.json -> forge geometry renders.
Picks the most 'normal' plots and renders them as a batch gallery so you can
see 'coordinate/bbox -> real footprint -> forge base image' with zero manual images.
"""
import json, forge

plots=json.load(open("plots.json", encoding="utf-8"))

def archetype(p):
    if p["floors"]>=6: return "tower"
    if p["floors"]<=2 and max(p["w"],p["d"])<=2: return "house"
    return "office"

# prefer compact, sensible footprints for a clean demo
plots=[p for p in plots if max(p["w"],p["d"])<=4]
plots.sort(key=lambda p:abs(p["w"]*p["d"]-6))     # nearest to ~6-tile buildings
pick=plots[:6]

specs=[dict(name=p["name"][:10], archetype=archetype(p),
            w=p["w"], d=p["d"], floors=p["floors"]) for p in pick]
n=forge.forge_batch(specs, "out_osm")
print(f"rendered {n} real-OSM buildings -> out_osm/spritesheet_preview.png")
for p,s in zip(pick,specs):
    print(f"  {p['name']:>10}  {p['w_m']}x{p['d_m']}m -> {s['w']}x{s['d']}t "
          f"f{s['floors']}  [{s['archetype']}]")
