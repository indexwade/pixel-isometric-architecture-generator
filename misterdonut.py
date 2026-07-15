# Faithful reproduction of the Mister Donut corner shop (Street View).
# Observed details: 2-storey corner shop; steep GREY MANSARD roof with shingle
# lines + glazed dormer/sunroom on the right slope; black fascia sign band
# ("mister Donut", white text + orange logo) wrapping the corner; ground floor
# in pale SAGE-GREEN horizontal siding; corner storefront glass on the right,
# a grey door + small window + little blue awning on the left.
import colorsys
from PIL import Image, ImageDraw, ImageFilter

HW,HH,PAD,SCALE,M = 16,8,4,7,1
W,D = 2,2
GH   = 24          # ground (green) floor top
ZF   = 33          # fascia band top
ZT   = 55          # mansard top (flat)
INS  = 0.60        # mansard inward slope (tiles)

def _rgb(h): h=h.lstrip('#'); return (int(h[0:2],16),int(h[2:4],16),int(h[4:6],16))
def shade(c,dl,ds=0.0,dh=0.0):
    if isinstance(c,str): c=_rgb(c)
    r,g,b=[x/255 for x in c]; h,l,s=colorsys.rgb_to_hls(r,g,b)
    l=min(1,max(0,l+dl)); s=min(1,max(0,s+ds)); h=(h+dh)%1
    r,g,b=colorsys.hls_to_rgb(h,l,s); return (round(r*255),round(g*255),round(b*255))

# palette sampled from the photo
roofR,roofL = (160,165,171),(128,133,140); shingle=(112,118,126); flatTop=(150,155,161)
fasciaR,fasciaL=(42,42,47),(33,33,38); white=(232,232,234); logo=(233,120,40)
wallR,wallL = (182,196,186),(150,168,157); sidR,sidL=(160,176,166),(132,150,140)
trim=(120,140,130)
glass,glassHi,glassFr=(74,88,88),(150,138,108),(120,138,130)
mglass,mglassFr=(190,207,209),(150,160,160)
door=(120,128,132); awn=(96,150,190)
ground=(122,122,126); groundL=shade(ground,-0.16); OUT=(34,40,40)

# bounds
cand=[(-M,-M,0),(W+M,-M,0),(W+M,D+M,0),(-M,D+M,0),
      (0,0,ZT),(W-INS,0,ZT),(W-INS,D-INS,ZT),(0,D-INS,ZT),(W,D,0)]
xs=[(gx-gy)*HW for gx,gy,gz in cand]; ys=[(gx+gy)*HH-gz for gx,gy,gz in cand]
OX=round(-min(xs)+PAD); OY=round(-min(ys)+PAD)
Wpx=round(max(xs)-min(xs))+PAD*2; Hpx=round(max(ys)-min(ys))+PAD*2
img=Image.new("RGBA",(Wpx,Hpx),(0,0,0,0)); dr=ImageDraw.Draw(img)
def P(gx,gy,gz): return (OX+(gx-gy)*HW, OY+(gx+gy)*HH-gz)
def quad(a,b,c,d,col): dr.polygon([P(*a),P(*b),P(*c),P(*d)],fill=col)
def line(a,b,col): dr.line([P(*a),P(*b)],fill=col)
# face point helpers
def R(u,z): return (W,u*D,z)          # right vertical face (gx=W), u:0..1 along gy
def L(u,z): return (u*W,D,z)          # left  vertical face (gy=D), u:0..1 along gx
def Rm(u,v): return (W-INS*v, u*D, ZF+(ZT-ZF)*v)   # right mansard slope
def Lm(u,v): return (u*W, D-INS*v, ZF+(ZT-ZF)*v)   # left  mansard slope

# 1. ground plot
quad((-M,-M,0),(W+M,-M,0),(W+M,D+M,0),(-M,D+M,0),ground)
for i in range(-M,W+M+1): line((i,-M,0),(i,D+M,0),groundL)
for j in range(-M,D+M+1): line((-M,j,0),(W+M,j,0),groundL)

# 2. ground floor green walls + siding lines
quad(R(0,0),R(1,0),R(1,GH),R(0,GH),wallR)
quad(L(0,0),L(1,0),L(1,GH),L(0,GH),wallL)
for k in range(1,7):
    z=GH*k/7; line(R(0,z),R(1,z),sidR); line(L(0,z),L(1,z),sidL)

# 2a. RIGHT face storefront glass (corner shop)
for c in range(3):
    u0=(c+0.10)/3; u1=(c+0.90)/3
    quad(R(u0,4),R(u1,4),R(u1,GH-2),R(u0,GH-2),glass)
    h0=u0+(u1-u0)*0.55; h1=u0+(u1-u0)*0.72
    quad(R(h0,5),R(h1,5),R(h1,GH-4),R(h0,GH-4),glassHi)
    line(R(u0,4),R(u0,GH-2),glassFr); line(R(u1,4),R(u1,GH-2),glassFr)

# 2b. LEFT face: door + small window + blue awning
quad(L(0.12,0),L(0.40,0),L(0.40,GH-5),L(0.12,GH-5),door)
line(L(0.36,4),L(0.36,GH-9),shade(door,+0.12))            # door handle side
quad(L(0.55,9),L(0.80,9),L(0.80,16),L(0.55,16),glass)     # small window
quad(L(0.10,GH-4),L(0.42,GH-4),L(0.42,GH-1),L(0.10,GH-1),awn)  # blue awning

# 3. fascia sign band (black, wraps corner) + white stripe + logo
quad(R(0,GH),R(1,GH),R(1,ZF),R(0,ZF),fasciaR)
quad(L(0,GH),L(1,GH),L(1,ZF),L(0,ZF),fasciaL)
line(R(0,GH+3),R(1,GH+3),white); line(L(0,GH+3),L(1,GH+3),shade(white,-0.08))
# white "text" ticks + orange logo dot
for c in range(6):
    u=0.16+c*0.12; quad(R(u,GH+6),R(u+0.05,GH+6),R(u+0.05,ZF-3),R(u,ZF-3),white)
quad(R(0.06,GH+6),R(0.12,GH+6),R(0.12,ZF-3),R(0.06,ZF-3),logo)
for c in range(4):
    u=0.30+c*0.14; quad(L(u,GH+6),L(u+0.05,GH+6),L(u+0.05,ZF-3),L(u,ZF-3),shade(white,-0.06))
quad(L(0.16,GH+6),L(0.22,GH+6),L(0.22,ZF-3),L(0.16,ZF-3),shade(logo,-0.05))

# 4. mansard roof slopes + shingle lines
quad(Rm(0,0),Rm(1,0),Rm(1,1),Rm(0,1),roofR)
quad(Lm(0,0),Lm(1,0),Lm(1,1),Lm(0,1),roofL)
for k in range(1,5):
    v=k/5; line(Rm(0,v),Rm(1,v),shingle); line(Lm(0,v),Lm(1,v),shade(shingle,-0.06))
# flat grey top
quad((0,0,ZT),(W-INS,0,ZT),(W-INS,D-INS,ZT),(0,D-INS,ZT),flatTop)

# 4a. mansard glazing: big sunroom glass on right slope, small window on left
quad(Rm(0.12,0.14),Rm(0.90,0.14),Rm(0.90,0.66),Rm(0.12,0.66),mglass)
line(Rm(0.50,0.14),Rm(0.50,0.66),mglassFr); line(Rm(0.12,0.40),Rm(0.90,0.40),mglassFr)
quad(Lm(0.14,0.20),Lm(0.40,0.20),Lm(0.40,0.58),Lm(0.14,0.58),shade(mglass,-0.10))

# 5. 1px keyline
a=img.split()[3].point(lambda v:255 if v>128 else 0)
dil=a.filter(ImageFilter.MaxFilter(3)); ring=Image.new("L",img.size,0)
rd,ad,dd=ring.load(),a.load(),dil.load()
for y in range(Hpx):
    for x in range(Wpx):
        if dd[x,y]>0 and ad[x,y]==0: rd[x,y]=255
ol=Image.new("RGBA",img.size,OUT+(0,)); ol.putalpha(ring)
img=Image.alpha_composite(ol,img)

base=r"C:\Users\index\AppData\Local\Temp\claude\C--Users-index-Documents-building\c1442734-3b33-4f31-b522-f2081611de2c\scratchpad"
img.save(base+r"\md_native.png")
img.resize((Wpx*SCALE,Hpx*SCALE),Image.NEAREST).save(base+r"\md_preview.png")
print("native",Wpx,"x",Hpx)
