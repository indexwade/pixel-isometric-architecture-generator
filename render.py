# Map2Pix prototype pipeline, reproduced in PIL to render a real PNG preview.
# Building: 大湘商事不動産 — 2-story yellow corner shop, dark glass storefront,
# 4-colour striped awning, flat roof. Palette sampled from the Street View photo.
from PIL import Image, ImageDraw, ImageFilter
import colorsys

HW, HH, FLOOR, PAD = 16, 8, 20, 4
W, D, F = 2, 2, 2          # footprint tiles, floors
WIN = 1                    # windows per tile
SCALE = 7                  # nearest-neighbour upscale
M = 1                      # ground margin (tiles)

def shade(rgb, dl, ds=0.0, dh=0.0):
    r,g,b = [c/255 for c in rgb]
    h,l,s = colorsys.rgb_to_hls(r,g,b)
    l=min(1,max(0,l+dl)); s=min(1,max(0,s+ds)); h=(h+dh)%1
    r,g,b = colorsys.hls_to_rgb(h,l,s)
    return (round(r*255),round(g*255),round(b*255))

# ---- palette sampled / tuned from the photo ----
WALL   = (233,180,33)                      # signature yellow
wallR  = shade(WALL,+0.07,-0.03)           # lit (right) face
wallL  = shade(WALL,-0.14,+0.02)           # shadow (left) face
roofR  = (86,80,72); roofL = shade(roofR,-0.14)
glassR = (44,40,48); glassL = shade(glassR,-0.10)   # dark storefront glass
glassHi= (96,104,120)                                # reflection highlight
brick  = (150,74,58)
winOn  = (244,232,186); winOff = (150,150,158)       # upper-floor windows
awn    = [(210,66,54),(64,150,88),(238,196,66),(66,112,182)]  # awning stripes
sign   = (240,240,238)                                # white sign panel
ground = (120,120,124); groundL = shade(ground,-0.16)  # pavement/corner plot
OUTLINE= (40,30,16)

# ---- geometry / projection ----
def bounds():
    cand=[(-M,-M,0),(W+M,-M,0),(W+M,D+M,0),(-M,D+M,0),
          (0,0,F*FLOOR),(W,0,F*FLOOR),(W,D,F*FLOOR),(0,D,F*FLOOR)]
    xs=[(gx-gy)*HW for gx,gy,gz in cand]; ys=[(gx+gy)*HH-gz for gx,gy,gz in cand]
    return min(xs),max(xs),min(ys),max(ys)
minx,maxx,miny,maxy=bounds()
OX=round(-minx+PAD); OY=round(-miny+PAD)
Wpx=round(maxx-minx)+PAD*2; Hpx=round(maxy-miny)+PAD*2

img=Image.new("RGBA",(Wpx,Hpx),(0,0,0,0))
dr=ImageDraw.Draw(img)
def P(gx,gy,gz): return (OX+(gx-gy)*HW, OY+(gx+gy)*HH-gz)
def quad(a,b,c,d,col): dr.polygon([P(*a),P(*b),P(*c),P(*d)],fill=col)

H=F*FLOOR

# 1. ground plot + tile grid
quad((-M,-M,0),(W+M,-M,0),(W+M,D+M,0),(-M,D+M,0),ground)
for i in range(-M,W+M+1): dr.line([P(i,-M,0),P(i,D+M,0)],fill=groundL)
for j in range(-M,D+M+1): dr.line([P(-M,j,0),P(W+M,j,0)],fill=groundL)

# 2. base walls (right lit, left shadow)
quad((W,0,0),(W,D,0),(W,D,H),(W,0,H),wallR)
quad((0,D,0),(W,D,0),(W,D,H),(0,D,H),wallL)

# 3. ground floor = storefront glass + brick base   (floor 0: z 0..FLOOR)
def storefront(face):
    span=D if face=='R' else W
    z0,z1=2,FLOOR-3
    n=max(1,round(span*3))
    gcol = glassR if face=='R' else glassL
    for c in range(n):
        u0=(c+0.12)/n*span; u1=(c+0.88)/n*span
        if face=='R': quad((W,u0,z0),(W,u1,z0),(W,u1,z1),(W,u0,z1),gcol)
        else:         quad((u0,D,z0),(u1,D,z0),(u1,D,z1),(u0,D,z1),gcol)
        # a slim glass highlight
        h0=u0+(u1-u0)*0.55; h1=u0+(u1-u0)*0.72
        if face=='R': quad((W,h0,z0+1),(W,h1,z0+1),(W,h1,z1-2),(W,h0,z1-2),glassHi)
        else:         quad((h0,D,z0+1),(h1,D,z0+1),(h1,D,z1-2),(h0,D,z1-2),glassHi)
    # brick base strip (z 0..2)
    bcol = brick if face=='R' else shade(brick,-0.08)
    if face=='R': quad((W,0,0),(W,span,0),(W,span,2),(W,0,2),bcol)
    else:         quad((0,D,0),(span,D,0),(span,D,2),(0,D,2),bcol)
storefront('R'); storefront('L')

# 4. awning band (4-colour stripes) at top of storefront, z FLOOR-3..FLOOR+2
def awning(face):
    span=D if face=='R' else W
    z0,z1=FLOOR-4,FLOOR+2
    n=max(4,round(span*4))
    for c in range(n):
        u0=c/n*span; u1=(c+1)/n*span
        col=awn[c%4]
        if face=='L': col=shade(col,-0.08)
        if face=='R': quad((W,u0,z0),(W,u1,z0),(W,u1,z1),(W,u0,z1),col)
        else:         quad((u0,D,z0),(u1,D,z0),(u1,D,z1),(u0,D,z1),col)
awning('R'); awning('L')

# 5. upper floor windows + a white sign panel   (floor 1: z FLOOR..2F)
import random
rng=random.Random(7)
def upper(face):
    span=D if face=='R' else W
    z0=FLOOR+4; z1=H-3
    zL=z0+2; zH=z1-2
    z0=FLOOR+6; z1=H-6; zL=z0+1; zH=z1-1
    n=max(1,round(span*WIN))
    for c in range(n):
        u0=(c+0.30)/n*span; u1=(c+0.70)/n*span
        col=winOn if rng.random()>0.4 else winOff
        if face=='R': quad((W,u0,zL),(W,u1,zL),(W,u1,zH),(W,u0,zH),col)
        else:         quad((u0,D,zL),(u1,D,zL),(u1,D,zH),(u0,D,zH),col)
upper('R'); upper('L')
# tall white sign panel on the corner (right face, near front edge)
quad((W,D*0.05,FLOOR+3),(W,D*0.34,FLOOR+3),(W,D*0.34,H+14),(W,D*0.05,H+14),sign)
dr.line([P(W,D*0.05,H+14),P(W,D*0.34,H+14)],fill=shade(sign,-0.2))

# 6. flat roof + parapet
quad((0,0,H),(W,0,H),(W,D,H),(0,D,H),roofR)
quad((W,0,H),(W,D,H),(W,D,H-2),(W,0,H-2),roofL)
quad((0,D,H),(W,D,H),(W,D,H-2),(0,D,H-2),roofL)

# 7. 1px keyline outline around silhouette (dilate alpha, subtract)
alpha=img.split()[3].point(lambda a:255 if a>128 else 0)
dil=alpha.filter(ImageFilter.MaxFilter(3))
edge=Image.eval(Image.composite(Image.new("L",img.size,255),
      Image.new("L",img.size,0),dil), lambda x:x)
ring=Image.new("L",img.size,0)
rd=ring.load(); ad=alpha.load(); dd=dil.load()
for y in range(Hpx):
    for x in range(Wpx):
        if dd[x,y]>0 and ad[x,y]==0: rd[x,y]=255
outline_layer=Image.new("RGBA",img.size,OUTLINE+(0,))
outline_layer.putalpha(ring)
img=Image.alpha_composite(outline_layer,img)  # outline behind fills

# 8. nearest-neighbour upscale
big=img.resize((Wpx*SCALE,Hpx*SCALE),Image.NEAREST)
out=r"C:\Users\index\AppData\Local\Temp\claude\C--Users-index-Documents-building\c1442734-3b33-4f31-b522-f2081611de2c\scratchpad\preview.png"
big.save(out)
img.save(out.replace("preview","preview_native"))
print("native", Wpx, "x", Hpx, "-> upscaled", big.size)
