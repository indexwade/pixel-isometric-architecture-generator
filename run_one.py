#!/usr/bin/env python
"""End-to-end ONE building: OSM plot -> forge grey massing -> Nano Banana img2img
(base + real Street View) -> pixel post-process. Full auto except the subject hint."""
import sys, json, base64, io, urllib.request, urllib.parse
from PIL import Image
import forge

NAME=sys.argv[1] if len(sys.argv)>1 else "b005"
MODEL=sys.argv[2] if len(sys.argv)>2 else "gemini-2.5-flash-image"
KEY=open(".gemini_key").read().strip()

SUBJECT={"b005":
 "A narrow 2-storey Tokyo backstreet food shop (izakaya). Ground floor: rustic "
 "weathered-wood storefront under a GREEN fabric awning with white text, flanked by "
 "tall RED-and-white vertical banner ads; small recessed entrance. Upper floor: pale "
 "beige/white wall with one small window and a thin balcony railing. Flat roof. It is "
 "squeezed between taller neighbours - render ONLY the central narrow shop. Take the exact "
 "colours from the photo: green awning, weathered brown wood, white upper wall, red banners.",
 "b019":
 "A narrow 2-storey traditional Japanese wooden machiya shop (Asakusa 'Yamatoya'). Upper "
 "floor: dark brown / near-black vertical wood-board cladding, with a recessed window behind "
 "a vertical wooden lattice (koushi) balcony. Between the floors: a carved horizontal WOODEN "
 "shop signboard. Ground floor: a deep INDIGO-BLUE noren fabric banner with white text across "
 "the top, and dark wooden shutter panels decorated with an ukiyo-e style figure; recessed "
 "entrance. Low near-flat roof. Render ONLY this central narrow shop, not the neighbours. "
 "Take exact colours from the photo: dark weathered wood browns, deep indigo-blue fabric, "
 "cream wooden signboard.",
}.get(NAME,"A small Tokyo building; take colours, materials and signage from the photo.")

# 1. plot -> grey massing base via forge
p=[x for x in json.load(open("plots.json",encoding="utf-8")) if x["name"]==NAME][0]
spec=dict(name=NAME, archetype="office", w=p["w"], d=p["d"], floors=p["floors"],
          palette=dict(wall="#b4b4b4", roof="#8c8c8c", glow="#d2d2d2"))
forge.forge_one(spec,"out"); base=f"out/{NAME}.png"
print(f"base: {p['w']}x{p['d']}t f{p['floors']} -> {base}")

def b64(path,maxside):
    im=Image.open(path).convert("RGB"); r=maxside/max(im.size)
    if r<1: im=im.resize((int(im.size[0]*r),int(im.size[1]*r)))
    b=io.BytesIO(); im.save(b,"PNG"); return base64.b64encode(b.getvalue()).decode()

PROMPT=f"""Repaint the attached images as ONE isometric pixel-art building sprite.

STYLE: late-1990s city-builder pixel art (SimCity 2000 / RollerCoaster Tycoon / TheoTown).
Strict 2:1 dimetric ISOMETRIC ORTHOGRAPHIC projection - never perspective. Hard-edged pixels,
NO anti-aliasing, cohesive limited palette, 1px dark keyline on the silhouette. Lighting from
UPPER-RIGHT (top lightest, right mid, left darkest), baked in, no cast shadows. Building on a
small isometric ground tile. Centered, fills ~80% of frame. Background: fill everything
behind the building with SOLID FLAT pure magenta #FF00FF - do NOT draw a transparency
checkerboard and no scenery (it will be keyed out to transparent).

CONDITION: image 1 is a plain grey 3D massing render = exact ground truth for silhouette,
footprint, floor count, camera angle and lighting. Keep that shape and tile alignment; only
turn it into detailed pixel art. Image 2 is the real Street View photo = source of real
colours, materials, storefront and signage.

SUBJECT: {SUBJECT}

OUTPUT: chunky native ~160px pixel-art look (nearest-neighbour), no ground beyond the tile base.
AVOID: photorealism, 3D-render look, gradients, soft shadows, blur, anti-aliasing, perspective,
people, cars, trees, neighbouring buildings, sky, roads, power lines, watermarks."""

body={"contents":[{"parts":[
    {"text":PROMPT},
    {"inline_data":{"mime_type":"image/png","data":b64(base,256)}},
    {"inline_data":{"mime_type":"image/jpeg","data":b64(f"sv/{NAME}.jpg",640)}},
]}],"generationConfig":{"responseModalities":["IMAGE"]}}
url=f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key="+urllib.parse.quote(KEY)
try:
    r=urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json"}),timeout=180)
    d=json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    print("HTTP",e.code,e.read().decode()[:400]); sys.exit(1)

raw=None
for c in d.get("candidates",[]):
    for part in c.get("content",{}).get("parts",[]):
        if part.get("text"): print("TEXT:",part["text"][:200])
        img=part.get("inline_data") or part.get("inlineData")
        if img: raw=f"gemini_{NAME}_raw.png"; open(raw,"wb").write(base64.b64decode(img["data"]))
if not raw:
    print("no image; finishReason:",[c.get("finishReason") for c in d.get("candidates",[])]); sys.exit(1)
gi=Image.open(raw); print("gemini raw:",gi.size,"->",raw)

# 2. chroma-key the magenta background -> transparent
im=gi.convert("RGBA"); px=im.load()
for y in range(im.size[1]):
    for x in range(im.size[0]):
        r_,g_,b_,a_=px[x,y]
        if r_>150 and b_>150 and g_<120: px[x,y]=(r_,g_,b_,0)   # magenta-ish -> clear
# 3. pixel post-process: downscale (LANCZOS) then harden alpha then nearest upscale
target=176; rr=target/max(im.size)
sm=im.resize((max(1,int(im.size[0]*rr)),max(1,int(im.size[1]*rr))),Image.LANCZOS)
sm.putalpha(sm.split()[3].point(lambda v:255 if v>128 else 0))
final=f"gemini_{NAME}_sprite.png"
sm.resize((sm.size[0]*4,sm.size[1]*4),Image.NEAREST).save(final)
print("sprite:",final)

# 4. comparison strip (transparent composited on neutral): base | raw | clean sprite
BG=(210,210,214)
def fit(p,h=360):
    x=Image.open(p).convert("RGBA"); r=h/x.size[1]
    x=x.resize((int(x.size[0]*r),h)); bg=Image.new("RGBA",x.size,BG+(255,))
    return Image.alpha_composite(bg,x).convert("RGB")
imgs=[fit(base),fit(raw),fit(final)]; W=sum(i.size[0] for i in imgs)+40
strip=Image.new("RGB",(W,360),(30,30,34)); x=0
for i in imgs: strip.paste(i,(x,0)); x+=i.size[0]+20
strip.save(f"compare_{NAME}.png"); print("compare: compare_%s.png"%NAME)
