#!/usr/bin/env python
"""Route C front-half: bbox -> real OSM footprints -> aligned tile plots (no key).

  python osm_plots.py  S W N E
Outputs plots.json (one plot per building) + coverage report.
Each plot = {name, tile:[gx,gy], w,d (tiles), floors, rot_deg, source}.
"""
import sys, json, math, urllib.request, urllib.parse

TILE_M = 6.0          # metres per isometric tile (tune to taste)
MIRRORS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass-api.de/api/interpreter"]

def overpass(bbox):
    s,w,n,e = bbox
    q=f'[out:json][timeout:25];(way["building"]({s},{w},{n},{e});'\
      f'relation["building"]({s},{w},{n},{e}););out geom tags;'
    for ep in MIRRORS:
        try:
            req=urllib.request.Request(ep,data=("data="+urllib.parse.quote(q)).encode(),
                headers={"User-Agent":"map2pix/0.1"})
            return json.loads(urllib.request.urlopen(req,timeout=40).read().decode())
        except Exception as ex:
            print(f"  {ep.split('/')[2]} -> {type(ex).__name__}", file=sys.stderr)
    raise SystemExit("all overpass mirrors failed")

def ll_to_m(pts, lat0):
    """equirectangular local metres around lat0."""
    k=math.cos(math.radians(lat0)); R=111320.0
    return [((p[1])*R*k, (p[0])*R) for p in pts]   # (x=lon, y=lat) metres

def min_area_rect(pts):
    """rotating-calipers-lite: try each edge angle, keep min-area bbox."""
    best=None
    for i in range(len(pts)-1):
        dx=pts[i+1][0]-pts[i][0]; dy=pts[i+1][1]-pts[i][1]
        a=math.atan2(dy,dx); ca,sa=math.cos(-a),math.sin(-a)
        xs=[ x*ca - y*sa for x,y in pts]; ys=[ x*sa + y*ca for x,y in pts]
        w=max(xs)-min(xs); h=max(ys)-min(ys)
        if best is None or w*h<best[0]: best=(w*h,w,h,math.degrees(a))
    return best[1],best[2],best[3]   # width_m, depth_m, rot_deg

LEVELS_BY_TYPE={"house":2,"detached":2,"residential":3,"apartments":4,
    "retail":2,"commercial":3,"office":5,"industrial":1,"warehouse":1,
    "school":3,"hospital":5,"yes":2}

def main():
    if len(sys.argv)==5:
        bbox=tuple(map(float,sys.argv[1:5]))
    else:
        bbox=(35.3388,139.6150,35.3408,139.6180)   # demo: Yokohama Kanazawa-ku
    print(f"bbox={bbox}  tile={TILE_M}m")
    data=overpass(bbox); els=[e for e in data["elements"] if e.get("geometry")]
    lat0=(bbox[0]+bbox[2])/2; lon0=(bbox[1]+bbox[3])/2
    originx=lon0*111320.0*math.cos(math.radians(lat0)); originy=lat0*111320.0
    plots=[]; n_lvl=0
    for i,e in enumerate(els):
        geom=[(g["lat"],g["lon"]) for g in e["geometry"]]
        if len(geom)<3: continue
        tg=e.get("tags",{})
        if tg.get("building") in ("roof","wall","fence"): continue     # not massing
        m=ll_to_m(geom,lat0)
        w_m,d_m,rot=min_area_rect(m)
        if w_m<d_m: w_m,d_m,rot=d_m,w_m,rot+90    # long side = w
        area=w_m*d_m
        if area<12 or area>4000: continue                              # tiny/huge
        if d_m>0 and w_m/d_m>5: continue                               # sliver (wall/rail)
        cx=sum(x for x,_ in m)/len(m); cy=sum(y for _,y in m)/len(m)
        clat=sum(p[0] for p in geom)/len(geom); clng=sum(p[1] for p in geom)/len(geom)
        lv=tg.get("building:levels")
        if lv is not None:
            try: floors=max(1,round(float(lv))); n_lvl+=1
            except: floors=LEVELS_BY_TYPE.get(tg.get("building","yes"),2)
        else:
            floors=LEVELS_BY_TYPE.get(tg.get("building","yes"),2)
        plots.append(dict(
            name=tg.get("name") or f"b{i:03d}",
            tile=[round((cx-originx)/TILE_M), round((cy-originy)/TILE_M)],
            w=min(6,max(1,round(w_m/TILE_M))), d=min(6,max(1,round(d_m/TILE_M))),
            w_m=round(w_m), d_m=round(d_m), ll=[round(clat,6),round(clng,6)],
            floors=floors, rot_deg=round(rot,1),
            source="osm:levels" if lv is not None else "osm:estimated",
            building=tg.get("building")))
    json.dump(plots,open("plots.json","w",encoding="utf-8"),indent=2,ensure_ascii=False)
    print(f"buildings raw={len(els)}  usable plots={len(plots)}")
    print(f"with real levels: {n_lvl}/{len(plots)}  "
          f"({100*n_lvl/max(1,len(plots)):.0f}%)  -> rest estimated by type")
    for p in plots[:8]:
        print(f"  {p['name']:>10}  {p['w']}x{p['d']}t f{p['floors']} "
              f"@tile{p['tile']}  [{p['source']}]")

if __name__=="__main__": main()
