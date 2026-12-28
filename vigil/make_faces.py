"""Original 1-bit, 200×144 Vigil artwork. Geometry is a bench-test candidate."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math
from vigil import ROLES, scale_fraction, HOME_MAJOR_TICKS, HOME_MINOR_TICKS, SOLAR_MAJOR_TICKS, SOLAR_MINOR_TICKS
OUT=Path(__file__).parent/"faces"
OUT.mkdir(exist_ok=True)
# Approximation from Argus's first front photograph, not a measured calibration.
# The pivot lies below the e-ink region. Bench photos establish actual endpoints.
PIVOT=(100,194)
SWEEP=(-45,45)
RADIUS=128
# House only: projected pivot and three needle angles estimated by rectifying
# the user's bench images IMG_0068 (0), IMG_0069 (50), IMG_0070 (100).
# IMG_0071 (18) independently matches the projected lower-range line.
# Scale quantities and actuator commands remain unchanged.
HOUSE_PIVOT=(103,229)
HOUSE_ANGLES=(-39.8,-2.3,37.2)
HOUSE_RADIUS=151
# Solar: same three bench photos, independently projected onto 200x144.
# Effective pivot fitted to the three needle lines; angles at the chosen
# tick radius are matched to the observed lines (parallax uncertainty remains).
SOLAR_PIVOT=(96,234)
SOLAR_ANGLES=(-39.4,-2.7,36.2)
SOLAR_RADIUS=147
def font(size, bold=False, mono=False):
    return ImageFont.truetype("DejaVuSansMono.ttf" if mono else ("DejaVuSansCondensed-Bold.ttf" if bold else "DejaVuSansCondensed.ttf"),size)
def track(draw, y, text, f, gap=1):
    widths=[draw.textlength(c,font=f) for c in text]
    x=(200-sum(widths)-gap*(len(text)-1))/2
    for c,w in zip(text,widths):
        draw.text((round(x),y),c,font=f,fill=0,anchor="lt")
        x+=w+gap
def point(frac,r,role=None):
    if role in ("home","solar"):
        left,middle,right=HOUSE_ANGLES if role=="home" else SOLAR_ANGLES
        a=math.radians(left+(middle-left)*frac*2 if frac<=.5
                       else middle+(right-middle)*(frac-.5)*2)
        cx,cy=HOUSE_PIVOT if role=="home" else SOLAR_PIVOT
    else:
        a=math.radians(SWEEP[0]+frac*(SWEEP[1]-SWEEP[0]))
        cx,cy=PIVOT
    return (cx+math.sin(a)*r, cy-math.cos(a)*r)
def base():
    i=Image.new("1",(200,144),1)
    return i,ImageDraw.Draw(i)
def scale(draw,role,lo,hi):
    grid=role=="grid"
    if role=="grid":
        ticks=[(v,True) for v in (-10,-5,-1,0,1,5,10)]+[(v,False) for v in (-7.5,-2.5,-.5,.5,2.5,7.5)]
    elif role=="home":
        ticks=sorted([(v,True) for v in HOME_MAJOR_TICKS]+[(v,False) for v in HOME_MINOR_TICKS])
    elif role=="solar":
        ticks=sorted([(v,True) for v in SOLAR_MAJOR_TICKS]+[(v,False) for v in SOLAR_MINOR_TICKS])
    else:
        ticks=[(lo+(hi-lo)*n/20,n%(5 if grid else 4)==0) for n in range(21)]
    for v,major in ticks:
        frac=scale_fraction(v,role)
        r=HOUSE_RADIUS if role=="home" else SOLAR_RADIUS if role=="solar" else RADIUS
        draw.line([point(frac,r,role),point(frac,r-(11 if major else 5),role)],fill=0,width=2 if major else 1)
        if major:
            label=f"{v:g}" if not grid or v<=0 else f"+{v:g}"
            # Offset the 2 kW label radially to clear the nearby centre label.
            if role=="solar":
                label_radius = r-30 if v==2 else r-18 if v in (0,5) else r-21
            else:
                label_radius = r-23
            x,y=point(frac,label_radius,role)
            draw.text((x,y),label,font=font(10 if role=="solar" else 11 if role=="home" else 12,mono=True),fill=0,anchor="mm")
    # Do not add a second arc: retain the high contrast of the physical needle.
TITLES={"solar":"SOLAR GEN","home":"HOUSE DEMAND","battery":"BATTERY SOC","grid":"GRID FLOW"}
for role,(_,unit,lo,hi,_) in ROLES.items():
    i,d=base()
    track(d,7,TITLES[role],font(16,True),1)
    d.line((14,30,186,30),fill=0)
    d.text((100,40),unit,font=font(13,True),fill=0,anchor="mt")
    scale(d,role,lo,hi)
    if role=="grid":
        d.text((10,132),"EXPORT",font=font(10,True),fill=0,anchor="lt")
        d.text((190,132),"IMPORT",font=font(10,True),fill=0,anchor="rt")
    track(d,131,"66BA",font(10,True),1)
    i.save(OUT/f"{role}.png")
for pos in (0,50,100):
    i,d=base()
    track(d,7,"BENCH TEST",font(16,True))
    d.text((100,32),f"NOT LIVE · {pos}%",font=font(13,True),anchor="mt",fill=0)
    for percent in (0,25,50,75,100):
        frac=percent/100
        d.line([point(frac,RADIUS+1),point(frac,RADIUS-18)],fill=0,width=3 if percent==pos else 1)
        d.text(point(frac,RADIUS-30),f"{percent}",font=font(11,mono=True),fill=0,anchor="mm")
    d.text((100,132),"ALIGN NEEDLE WITH MARK",font=font(10,True),fill=0,anchor="mt")
    i.save(OUT/f"bench-{pos}.png")
i,d=base()
track(d,22,"NO LIVE DATA",font(19,True))
d.text((100,68),"READING INVALID",font=font(14,True),fill=0,anchor="mm")
track(d,115,"66BA",font(12,True))
i.save(OUT/"fault.png")
