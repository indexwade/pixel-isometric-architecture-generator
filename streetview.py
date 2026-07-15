#!/usr/bin/env python
"""Route B: plots.json -> auto-fetch a real Street View facade per building.
For each plot: find nearest pano (free metadata), aim heading pano->building,
fetch one facade image. Skips buildings with no coverage. No manual screenshots.
"""
import json, math, os, urllib.request, urllib.parse, sys
KEY=open(".maps_key").read().strip()
OUT="sv"; os.makedirs(OUT,exist_ok=True)
SIZE="640x640"; FOV="78"; PITCH="8"

def bearing(a,b):
    la1,la2=math.radians(a[0]),math.radians(b[0]); dl=math.radians(b[1]-a[1])
    y=math.sin(dl)*math.cos(la2)
    x=math.cos(la1)*math.sin(la2)-math.sin(la1)*math.cos(la2)*math.cos(dl)
    return (math.degrees(math.atan2(y,x))+360)%360

def meta(lat,lng):
    u="https://maps.googleapis.com/maps/api/streetview/metadata?"+urllib.parse.urlencode(
        {"location":f"{lat},{lng}","source":"outdoor","key":KEY})
    return json.loads(urllib.request.urlopen(u,timeout=30).read().decode())

def fetch(pano,heading,name):
    u="https://maps.googleapis.com/maps/api/streetview?"+urllib.parse.urlencode(
        {"size":SIZE,"location":f"{pano[0]},{pano[1]}","heading":round(heading,1),
         "pitch":PITCH,"fov":FOV,"source":"outdoor","key":KEY})
    open(f"{OUT}/{name}.jpg","wb").write(urllib.request.urlopen(u,timeout=40).read())

def main():
    plots=json.load(open("plots.json",encoding="utf-8"))
    limit=int(sys.argv[1]) if len(sys.argv)>1 else len(plots)
    ok=skip=0
    for p in plots:
        if ok>=limit: break
        if "ll" not in p: continue
        lat,lng=p["ll"]; md=meta(lat,lng)
        if md.get("status")!="OK":
            skip+=1; print(f"  {p['name']:>10}  no coverage ({md.get('status')})"); continue
        pano=(md["location"]["lat"],md["location"]["lng"])
        h=bearing(pano,(lat,lng))
        fetch(pano,h,p["name"]); ok+=1
        print(f"  {p['name']:>10}  pano {md.get('date')} heading {h:5.1f} -> {OUT}/{p['name']}.jpg")
    print(f"fetched {ok}, skipped {skip} (no coverage)")

if __name__=="__main__": main()
