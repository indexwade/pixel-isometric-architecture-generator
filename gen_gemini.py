#!/usr/bin/env python
"""Milestone-1: forge base + real photo -> Nano Banana -> isometric pixel sprite."""
import sys, json, base64, io, urllib.request, urllib.parse
from PIL import Image

KEY=open(".gemini_key").read().strip()
MODEL=sys.argv[1] if len(sys.argv)>1 else "gemini-2.5-flash-image"

def b64(path, maxside=640):
    im=Image.open(path).convert("RGB")
    if max(im.size)>maxside:
        r=maxside/max(im.size); im=im.resize((int(im.size[0]*r),int(im.size[1]*r)))
    buf=io.BytesIO(); im.save(buf,"PNG"); return base64.b64encode(buf.getvalue()).decode()

PROMPT="""Repaint the attached images as ONE isometric pixel-art building sprite.

STYLE: late-1990s city-builder pixel art (SimCity 2000 / RollerCoaster Tycoon / TheoTown).
Strict 2:1 dimetric ISOMETRIC, ORTHOGRAPHIC projection - never perspective. Hard-edged
pixels, NO anti-aliasing, cohesive limited palette, 1px dark keyline on the silhouette.
Lighting fixed from the UPPER-RIGHT (top lightest, right mid, left darkest), baked in,
no cast shadows. Building on a small isometric ground tile. TRANSPARENT background. Centered.

CONDITION: image 1 is a plain 3D massing render - use it as the exact ground truth for
silhouette, footprint, floor count, roof shape, camera angle and lighting. Image 2 is the
real street photo - take real colours, materials, storefront and signage from it.

SUBJECT (Mister Donut corner shop): preserve in priority order -
- roof: steep GREY mansard/slate roof with shingle lines + a glazed dormer/sunroom
- walls: pale sage-green horizontal siding, 2 storeys
- ground floor: corner storefront glass; side door with a small blue awning
- signage: black fascia band reading "mister Donut", white text + orange logo
Keep proportions, the corner layout and the real colours recognizable.

OUTPUT: one image, transparent background, chunky native ~160px pixel-art look
(nearest-neighbour), no ground beyond the single tile base.
AVOID: photorealism, 3D-render look, gradients, soft shadows, blur, anti-aliasing,
perspective, background scenery, sky, roads, cars, people, bicycles, power lines, watermarks."""

body={"contents":[{"parts":[
    {"text":PROMPT},
    {"inline_data":{"mime_type":"image/png","data":b64("md_native.png",256)}},
    {"inline_data":{"mime_type":"image/jpeg",
        "data":b64(r"C:\Users\index\.claude\uploads\c1442734-3b33-4f31-b522-f2081611de2c\76e7b8df-1000034288.png",640)}},
]}],
"generationConfig":{"responseModalities":["IMAGE"]}}

url=f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key="+urllib.parse.quote(KEY)
req=urllib.request.Request(url,data=json.dumps(body).encode(),
    headers={"Content-Type":"application/json"})
try:
    r=urllib.request.urlopen(req,timeout=120); d=json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    print("HTTP",e.code); print(e.read().decode()[:600]); sys.exit(1)

saved=0
for c in d.get("candidates",[]):
    for p in c.get("content",{}).get("parts",[]):
        if "text" in p: print("TEXT:",p["text"][:400])
        img=p.get("inline_data") or p.get("inlineData")
        if img:
            out=f"gemini_md_{MODEL.replace('.','_')}.png"
            open(out,"wb").write(base64.b64decode(img["data"])); saved+=1
            im=Image.open(out); print("SAVED",out,im.size)
if not saved:
    print("no image. finishReason:",[c.get("finishReason") for c in d.get("candidates",[])])
    print(json.dumps(d)[:500])
