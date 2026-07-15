#!/usr/bin/env python
"""
Map2Pix Forge — standard, config-driven pixel-isometric building pipeline.

One fixed pipeline; every building is a spec, not new code.

  single :  python forge.py shop.json
  batch  :  python forge.py batch buildings.json     # -> spritesheet + manifest
  photo  :  spec may set "palette": {"photo": "path.png"}  -> colours auto-sampled

Spec (JSON):
  {
    "name": "daisho",
    "archetype": "jp_corner_shop",   # preset: sets defaults + features
    "w": 2, "d": 2, "floors": 2,     # override any preset field
    "roof": "flat",                  # flat | hip | attic
    "palette": {"wall":"#e9b421","roof":"#564f48","glow":"#f4e8ba"}
    # or  "palette": {"photo": "df23e222.png"}
  }

Backends share this spec. Tier-1 = procedural (this file, offline, ~free).
Tier-2 = swap render_procedural() for a 3D-Tiles + Nano-Banana img2img call;
same spec in, same {sprite.png, building.json} out.
"""
import sys, os, json, colorsys, random
from PIL import Image, ImageDraw, ImageFilter

HW, HH, FLOOR, PAD, SCALE, M = 16, 8, 20, 4, 7, 1

# ---------- archetype presets (features are just flags) ----------
PRESETS = {
    "jp_corner_shop": dict(w=2, d=2, floors=2, roof="flat", win=1,
        ground="storefront", awning=True, corner_sign=True,
        palette=dict(wall="#e9b421", roof="#564f48", glow="#f4e8ba")),
    "office": dict(w=3, d=2, floors=8, roof="flat", win=2,
        ground="windows", awning=False, corner_sign=False,
        palette=dict(wall="#8a94a6", roof="#3d434f", glow="#bfe0ef")),
    "house": dict(w=1, d=1, floors=2, roof="hip", win=1,
        ground="windows", awning=False, corner_sign=False,
        palette=dict(wall="#c8b28e", roof="#8a4b3a", glow="#f6e6b0")),
    "tower": dict(w=2, d=2, floors=14, roof="flat", win=3,
        ground="windows", awning=False, corner_sign=False,
        palette=dict(wall="#5f6b86", roof="#2b3242", glow="#8fd6e6")),
}

# ---------- colour ----------
def _rgb(h): h=h.lstrip("#"); return (int(h[0:2],16),int(h[2:4],16),int(h[4:6],16))
def shade(c, dl, ds=0.0, dh=0.0):
    if isinstance(c,str): c=_rgb(c)
    r,g,b=[x/255 for x in c]; h,l,s=colorsys.rgb_to_hls(r,g,b)
    l=min(1,max(0,l+dl)); s=min(1,max(0,s+ds)); h=(h+dh)%1
    r,g,b=colorsys.hls_to_rgb(h,l,s); return (round(r*255),round(g*255),round(b*255))

def sample_photo(path):
    """Sample wall/roof/glow from a photo (sky-white & shadow-black dropped)."""
    im=Image.open(path).convert("RGB").resize((48,48))
    buckets={}
    for r,g,b in im.getdata():
        h,l,s=colorsys.rgb_to_hls(r/255,g/255,b/255)
        if l>0.9 or l<0.08: continue
        k=(r//32,g//32,b//32); o=buckets.setdefault(k,[0,0,0,0,0.0])
        o[0]+=1;o[1]+=r;o[2]+=g;o[3]+=b;o[4]+=l
    if not buckets: return None
    cl=[dict(n=o[0],r=o[1]/o[0],g=o[2]/o[0],b=o[3]/o[0],l=o[4]/o[0]) for o in buckets.values()]
    cl.sort(key=lambda o:-o["n"]); top=cl[:6]
    wall=min(top,key=lambda o:abs(o["l"]-0.5)); roof=min(top,key=lambda o:o["l"])
    glow=max(top,key=lambda o:o["l"])
    hx=lambda o:"#%02x%02x%02x"%(round(o["r"]),round(o["g"]),round(o["b"]))
    return dict(wall=hx(wall), roof=hx(roof),
                glow=hx(glow) if glow["l"]>0.55 else "#f4e8ba")

# ---------- spec resolution ----------
def resolve(spec):
    s=dict(PRESETS.get(spec.get("archetype","jp_corner_shop"),{}))
    for k,v in spec.items():
        if k=="palette": continue
        s[k]=v
    pal=dict(s.get("palette",{})); pal.update(spec.get("palette",{}) or {})
    if "photo" in pal:
        got=sample_photo(pal["photo"])
        if got: pal={**got, **{k:v for k,v in pal.items() if k!="photo"}}
    s["palette"]=pal
    return s

# ---------- procedural renderer (Tier-1) ----------
def render_procedural(s):
    W,D,F=s["w"],s["d"],s["floors"]; H=F*FLOOR
    roof=s.get("roof","flat"); pal=s["palette"]
    wall=pal["wall"]
    wallR,wallL=shade(wall,+0.07,-0.03),shade(wall,-0.14,+0.02)
    roofR=_rgb(pal["roof"]); roofL=shade(roofR,-0.14)
    glassR,glassL,glassHi=(44,40,48),(38,34,42),(96,104,120)
    brick=(150,74,58)
    winOn=_rgb(pal["glow"]); winOff=(150,150,158)
    awn=[(210,66,54),(64,150,88),(238,196,66),(66,112,182)]
    sign=(240,240,238); ground=(120,120,124); groundL=shade(ground,-0.16)
    OUT=shade(wall,-0.34,+0.02)
    rise = round(FLOOR*1.4*min(W,D)/2) if roof=="hip" else (round(FLOOR*1.1) if roof=="attic" else 0)

    cand=[(-M,-M,0),(W+M,-M,0),(W+M,D+M,0),(-M,D+M,0),
          (0,0,H),(W,0,H),(W,D,H),(0,D,H),(W/2,D/2,H+rise)]
    xs=[(gx-gy)*HW for gx,gy,gz in cand]; ys=[(gx+gy)*HH-gz for gx,gy,gz in cand]
    OX=round(-min(xs)+PAD); OY=round(-min(ys)+PAD)
    Wpx=round(max(xs)-min(xs))+PAD*2; Hpx=round(max(ys)-min(ys))+PAD*2
    img=Image.new("RGBA",(Wpx,Hpx),(0,0,0,0)); dr=ImageDraw.Draw(img)
    def P(gx,gy,gz): return (OX+(gx-gy)*HW, OY+(gx+gy)*HH-gz)
    def quad(a,b,c,d,col): dr.polygon([P(*a),P(*b),P(*c),P(*d)],fill=col)

    # ground plot + grid
    quad((-M,-M,0),(W+M,-M,0),(W+M,D+M,0),(-M,D+M,0),ground)
    for i in range(-M,W+M+1): dr.line([P(i,-M,0),P(i,D+M,0)],fill=groundL)
    for j in range(-M,D+M+1): dr.line([P(-M,j,0),P(W+M,j,0)],fill=groundL)
    # walls
    quad((W,0,0),(W,D,0),(W,D,H),(W,0,H),wallR)
    quad((0,D,0),(W,D,0),(W,D,H),(0,D,H),wallL)

    rng=random.Random(s.get("seed",7))
    def face_span(f): return D if f=="R" else W
    def px(f,u,z): return (W,u,z) if f=="R" else (u,D,z)

    # ground floor
    for f in ("R","L"):
        span=face_span(f)
        if s.get("ground")=="storefront":
            n=max(1,round(span*3)); gc=glassR if f=="R" else glassL
            for c in range(n):
                u0=(c+0.12)/n*span; u1=(c+0.88)/n*span
                quad(px(f,u0,2),px(f,u1,2),px(f,u1,FLOOR-3),px(f,u0,FLOOR-3),gc)
                h0=u0+(u1-u0)*0.55; h1=u0+(u1-u0)*0.72
                quad(px(f,h0,3),px(f,h1,3),px(f,h1,FLOOR-5),px(f,h0,FLOOR-5),glassHi)
            bc=brick if f=="R" else shade(brick,-0.08)
            quad(px(f,0,0),px(f,span,0),px(f,span,2),px(f,0,2),bc)
        # else: yellow wall stays (windows added in upper loop for floor 0 too)

    # awning band
    if s.get("awning"):
        for f in ("R","L"):
            span=face_span(f); n=max(4,round(span*4))
            for c in range(n):
                u0=c/n*span; u1=(c+1)/n*span; col=awn[c%4]
                if f=="L": col=shade(col,-0.08)
                quad(px(f,u0,FLOOR-4),px(f,u1,FLOOR-4),px(f,u1,FLOOR+2),px(f,u0,FLOOR+2),col)

    # upper-floor windows
    start = 1 if s.get("ground")=="storefront" else 0
    for f in ("R","L"):
        span=face_span(f); n=max(1,round(span*s.get("win",2)))
        for fl in range(start,F):
            z0=fl*FLOOR+6; z1=fl*FLOOR+FLOOR-6
            if z1<=z0: z0=fl*FLOOR+4; z1=fl*FLOOR+FLOOR-4
            for c in range(n):
                u0=(c+0.30)/n*span; u1=(c+0.70)/n*span
                col=winOn if rng.random()>0.4 else winOff
                quad(px(f,u0,z0),px(f,u1,z0),px(f,u1,z1),px(f,u0,z1),col)

    # corner sign
    if s.get("corner_sign"):
        quad((W,D*0.05,FLOOR+3),(W,D*0.34,FLOOR+3),(W,D*0.34,H+14),(W,D*0.05,H+14),sign)

    # roof
    if rise>0:
        ap=P(W/2,D/2,H+rise)
        dr.polygon([P(W,0,H),P(W,D,H),ap],fill=roofR)
        dr.polygon([P(W,D,H),P(0,D,H),ap],fill=roofL)
    else:
        quad((0,0,H),(W,0,H),(W,D,H),(0,D,H),roofR)
        quad((W,0,H),(W,D,H),(W,D,H-2),(W,0,H-2),roofL)
        quad((0,D,H),(W,D,H),(W,D,H-2),(0,D,H-2),roofL)

    # 1px keyline
    a=img.split()[3].point(lambda v:255 if v>128 else 0)
    dil=a.filter(ImageFilter.MaxFilter(3)); ring=Image.new("L",img.size,0)
    rd,ad,dd=ring.load(),a.load(),dil.load()
    for y in range(Hpx):
        for x in range(Wpx):
            if dd[x,y]>0 and ad[x,y]==0: rd[x,y]=255
    ol=Image.new("RGBA",img.size,OUT+(0,)); ol.putalpha(ring)
    img=Image.alpha_composite(ol,img)
    return img, (Wpx,Hpx)

# ---------- packaging ----------
def theotown_json(s,size):
    w,h=size; price=round(s["w"]*s["d"]*s["floors"]*140 + s["w"]*s["d"]*600)
    return dict(id=f"$map2pix.{s.get('name','b')}", type="building",
        author="Map2Pix", width=s["w"], height=s["d"], price=price,
        needs=dict(power=-(-s["floors"]*s["w"]*s["d"]//3),
                   water=-(-s["floors"]*s["w"]*s["d"]//4)),
        frames=[dict(bmp=f"{s.get('name','building')}.png", handleY=h-PAD)])

def forge_one(spec, outdir):
    s=resolve(spec); img,size=render_procedural(s)
    name=s.get("name","building"); os.makedirs(outdir,exist_ok=True)
    img.save(os.path.join(outdir,f"{name}.png"))                       # native sprite
    img.resize((size[0]*SCALE,size[1]*SCALE),Image.NEAREST).save(
        os.path.join(outdir,f"{name}_preview.png"))                    # upscaled preview
    with open(os.path.join(outdir,f"{name}.json"),"w") as f:
        json.dump(theotown_json(s,size),f,indent=2)
    return name,size

def forge_batch(specs, outdir):
    rendered=[(resolve(sp),)+render_procedural(resolve(sp)) for sp in specs]
    pad=8; cw=max(im.size[0] for _,im,_ in rendered)+pad
    ch=max(im.size[1] for _,im,_ in rendered)+pad
    cols=min(len(rendered),6); rows=-(-len(rendered)//cols)
    sheet=Image.new("RGBA",(cw*cols,ch*rows),(0,0,0,0)); man=[]
    for i,(s,im,size) in enumerate(rendered):
        x=(i%cols)*cw; y=(i//cols)*ch; sheet.paste(im,(x,y),im)
        man.append(dict(name=s.get("name","b"),x=x,y=y,w=size[0],h=size[1]))
    os.makedirs(outdir,exist_ok=True)
    sheet.save(os.path.join(outdir,"spritesheet.png"))
    sheet.resize((sheet.size[0]*3,sheet.size[1]*3),Image.NEAREST).save(
        os.path.join(outdir,"spritesheet_preview.png"))
    json.dump(man,open(os.path.join(outdir,"manifest.json"),"w"),indent=2)
    return len(rendered)

# ---------- cli ----------
if __name__=="__main__":
    args=sys.argv[1:]
    out=os.path.join(os.path.dirname(os.path.abspath(__file__)),"out")
    if args and args[0]=="batch":
        specs=json.load(open(args[1]))
        n=forge_batch(specs,out); print(f"batch: {n} buildings -> {out}/spritesheet.png")
    else:
        spec=json.load(open(args[0]))
        name,size=forge_one(spec,out)
        print(f"{name}: {size[0]}x{size[1]}px -> {out}/{name}_preview.png")
