"""Create the two Veridant print layouts and the UV sheet for the planted beds."""
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

RESOURCE = "materials/veridant/terrace-v1"
DEST = Path(__file__).resolve().parents[1]/"Assets"/RESOURCE


def lettering(d, text, font, size, x, y, ink, track=0, align="center"):
    directory = Path(os.environ.get("VERIDANT_FONTS", "C:/Windows/Fonts"))
    face = ImageFont.truetype(str(directory/font), 2*size)
    length = sum(face.getlength(c) for c in text) + 2*track*(len(text)-1)
    left = x*2 - {"center":.5, "left":0, "right":1}[align]*length
    for c in text:
        d.text((left,y*2),c,fill=ink,font=face,anchor="lm")
        left += face.getlength(c)+track*2


def stationery(poster):
    """A small two-colour coastal print with a terracotta sun and the resort wave mark."""
    w = 682 if poster else 768
    paper, ink, red, gold = "#f2e6ca", "#123336", "#ac452b", "#a27944"
    image = Image.new("RGB",(w*2,2048),paper)
    d = ImageDraw.Draw(image)
    rng = np.random.default_rng(135)
    def xy(x,y):
        return (2*x,2*y)
    def line(points,fg,width=2):
        d.line([xy(*p) for p in points],fg,width=width*2,joint="curve")
    def fill(points,fg):
        d.polygon([xy(*p) for p in points],fg)
    def disk(x,y,rx,ry,fg):
        d.ellipse((xy(x-rx,y-ry),xy(x+rx,y+ry)),fg)
    def waves(y,r,fg):
        for j in range(3):
            line([(w/2+u*r,y+(.22*j+.10*math.sin(u*math.tau))*r)
                  for u in np.linspace(-1,1,80)],fg,4 if poster else 3)
    def coast(left,top,width,height):
        # Restrained screenprint. The same headland appears on each piece.
        def pt(x,y):
            return (left+x*width,top+y*height)
        def land(pts,c):
            fill([pt(*v) for v in pts],c)
        def stroke(pts,c,t=2):
            line([pt(*v) for v in pts],c,t)
        disk(*pt(.66,.38),height*.192,height*.192,"#cf643b")
        land([(0,.48),(.18,.41),(.29,.47),(.34,.45),(.55,.57),(.63,.55),(.74,.58),(.89,.48),(1,.46),(1,.75),(0,.75)],"#b2b8a2")
        land([(0,.69),(.1,.52),(.28,.54),(.43,.62),(.55,.72),(.65,.72),(.85,.60),(1,.54),(1,.75),(0,.75)],"#698784")
        land([(0,.714),(1,.714),(1,1),(0,1)],"#245f63")
        for i in range(46 if poster else 21):
            y=.723+rng.random()*.27
            x=.09+.85*rng.random()
            stroke([(x,y),(min(.99,x+.012+rng.random()*.06),y)],"#8db4a8",2)
        for i in range(12):
            y=.722+i*.0215
            x=.66+rng.uniform(-.03,.03)
            a=rng.uniform(.009,.052)
            stroke([(x-a,y),(x+a,y)],"#e9bc80",2)
        land([(.7,.714),(.78,.675),(.82,.612),(.88,.60),(.91,.555),(1,.48),(1,.715)],ink)
        # Chalk village on the headland, a little lateen sail in the bay.
        for x,y in ((.82,.61),(.872,.58),(.925,.556)):
            land([(x,y), (x+.054,y),(x+.054,y-.046),(x,y-.046)],paper)
            land([(x-.007,y-.046),(x+.028,y-.069),(x+.061,y-.046)],red)
            stroke([(x+.02,y-.01),(x+.02,y-.028)],ink,2)
        land([(.457,.83),(.517,.83),(.50,.845),(.47,.845)],ink)
        land([(.486,.815),(.486,.682),(.453,.815)],paper)
        land([(.495,.815),(.495,.71),(.52,.815)],paper)
        land([(0,.69),(.075,.625),(.19,.66),(.28,.713),(.34,.808),(.39,.842),(0,.91)],ink)
        for x,h in ((.071,.5),(.117,.39),(.171,.3),(.231,.17)):
            rad=.022*min(1,h*2.7)
            pts=[pt(x+sign*rad*math.sin(t*math.pi)**.72*(1.2-t*.5),.707-h*t)
                 for sign in (-1,1) for t in np.linspace(0 if sign<0 else 1,1 if sign<0 else 0,25)]
            fill(pts,ink)
        for x,y in ((.365,.235),(.44,.31),(.394,.35)):
            stroke([(x-.022,y-.018),(x-.01,y-.016),(x,y),(x+.012,y-.019),(x+.025,y-.025)],ink,2)
    sans="calibrib.ttf"
    if poster:
        coast(0,108,w,747)
        waves(66,43,red)
        lettering(d,"VERIDANT","georgia.ttf",78,w/2,186,ink,9)
        lettering(d,"T H E   R I V I E R A",sans,27,w/2,907,ink,3)
        line([(91,955),(w-91,955)],gold)
        lettering(d,"GUEST INFORMATION",sans,20,w/2,982,red,4)
    else:
        d.rectangle((xy(21,21),xy(w-21,1003)),outline=gold,width=4)
        waves(53,36,red)
        lettering(d,"VERIDANT","georgia.ttf",75,w/2,131,ink,9)
        lettering(d,"TERRACE CAFÉ",sans,28,w/2,202,red,7)
        coast(62,218,w-124,215)
        for title,y in (("COFFEE",486),("COLD DRINKS",780)):
            lettering(d,title,sans,28,66,y,red,4,"left")
            line([((240 if y==486 else 341),y+1),(w-68,y+1)],gold,2)
        for y,name,price in ((547,"Espresso","3"),(604,"Americano","4"),(661,"Cappuccino","5"),
                            (718,"Caffè latte","5"),(844,"Lemon granita","6"),
                            (901,"Blood orange soda","5")):
            lettering(d,name,"georgia.ttf",43,66,y,ink,0,"left")
            lettering(d,price,"georgia.ttf",42,w-69,y,ink,0,"right")
        line([(67,949),(w-67,949)],gold)
        lettering(d,"PRICES IN EUROS",sans,18,w/2,971,red,4)
    # A pair of small print faces share one texture and material.
    return image.resize((512,1024),Image.Resampling.LANCZOS)


def write_prints(where):
    print_sheet=Image.new("RGB",(1024,1024))
    for page in (0,1):
        print_sheet.paste(stationery(page),(page*512,0))
    print_sheet.save(where/"terrace_print.png")


def foliage(where):
    """Eight silhouettes with dark bases, highlights on folded leaves and floret clusters."""
    sheet=Image.new("RGBA",(1024,1024))
    for tile in range(8):
        rng=np.random.default_rng(234+tile)
        plane=Image.new("RGBA",(512,1024))
        d=ImageDraw.Draw(plane)
        def tint(base,k):
            return tuple(max(0,min(255,round(c*k))) for c in base)
        def xy(p):
            return (2*p[0],1024-2*p[1])
        def stroke(a,b,base,w):
            d.line([xy(a),xy(b)],base,width=max(1,round(2*w)))
        def oval(x,y,u,v,c):
            d.ellipse([xy((x-u,y+v)),xy((x+u,y-v))],c)
        def blade(a,b,r,base,curve=0):
            x,y=b[0]-a[0],b[1]-a[1]
            n=math.hypot(x,y)
            def pt(t,s):
                disp=math.sin(t*math.pi)**.79*(s*r+curve)
                return (a[0]+t*x-disp*y/n,a[1]+t*y+disp*x/n)
            for side,scale in ((-1,.86),(1,1.13)):
                samples=14 if r>15 else 5
                for j in range(samples):
                    t=j/samples
                    t1=(j+1)/samples
                    k=(.51+.54*t+.15*math.sin(t*3.14))*scale
                    l=[pt(t,0),pt(t1,0),pt(t1,side),pt(t,side)]
                    d.polygon([xy(p) for p in l],tint(base,k))
                    if r>22:
                        stroke(pt(t,0),pt(t1,0),tint(base,1.39*k),3)
                        stroke(pt(t,0),pt(min(1,t+.18),side*.91),tint(base,1.045*k),1.7)
                        stroke(pt(t,side),pt(t1,side),tint(base,1.34*k),2.1)
        if tile in (0,1,2,3):
            branched=tile in (2,3)
            for j in range(5 if branched else 3):
                xx=128+(-1)**j*(.5+j)*(18 if branched else 33)
                height=488-j*rng.uniform(20,46)
                def pos(t):
                    return (128+(xx-128)*t+math.sin(t*3.8+j)*10*t,t*height)
                for k in range(12):
                    stroke(pos(k/12),pos((k+1)/12),tint((113,134,68),.48+.042*k),4.9-k*.19)
                for i in range(8 if branched else 7):
                    t=.072+i*(.111 if branched else .083)
                    x,y=pos(t)
                    for sign in (-1,1):
                        w=sign*rng.uniform(20,61)*(1-.49*t)
                        h=rng.uniform(16,60)
                        c=tint((72,109,47) if branched else (109,136,95),rng.uniform(.65,1.03)*(.69+.36*t))
                        blade((x,y),(min(249,max(7,x+w)),min(505,y+h)),rng.uniform(7.2,15.5) if branched else 6,c,sign*rng.uniform(-3,9))
                if not branched:
                    for i in range(13):
                        t=.705+.29*i/12
                        x,y=pos(t)
                        side=(-1)**i
                        size=(15+.9*(i%2))*(1-.042*i)
                        color=(128,95,174) if tile==0 else (164,143,203)
                        for k in range(4):
                            a=x+side*rng.uniform(-.16,1.1)*size
                            b=y+rng.uniform(-5,5)
                            oval(a,b,size*.51,size*.85,tint(color,rng.uniform(.65,1.05)))
                            oval(a+side*2,b+size*.44,size*.42,size*.35,tint(color,rng.uniform(1.05,1.39)))
                elif tile==3:
                    for t in (.89,.977):
                        x,y=pos(t)
                        x+=rng.uniform(-9,9)
                        for a in range(5):
                            theta=a*math.tau/5+j
                            oval(x+10*math.cos(theta),y+10*math.sin(theta),8,9,(250,232,195))
                        oval(x,y,5.4,5.4,(240,159,52))
        elif tile in (4,5,6):
            color=[(85,119,71),(133,151,104),(184,134,69)][tile-4]
            blade((128,0),(128,507),105,color,6)
        else:
            for i in range(32):
                a=rng.uniform(-109,109)
                blade((128+a*.23,0),(128+a,rng.uniform(290,502)),
                      rng.uniform(3,7),tint((131,144,68),rng.uniform(.58,1.2)),rng.uniform(-14,14))
        sheet.paste(plane.resize((256,512),Image.Resampling.LANCZOS),((tile%4)*256,(tile//4)*512))
    rgba=np.array(sheet)
    # Extend the nearest leaf colour through empty texels for clean mip edges.
    nearest=distance_transform_edt(rgba[:,:,3]<100,return_distances=False,return_indices=True)
    Image.fromarray(rgba[nearest[0],nearest[1],:3]).save(where/"sprigs.png")
    Image.fromarray(rgba[:,:,3]).save(where/"sprigs_mask.png")


def materials(where):
    where.mkdir(parents=True,exist_ok=True)
    write_prints(where)
    foliage(where)
    def vmat(name,texture,rough,tint="[1 1 1 1]",cutout=False):
        text=['// Tools/veridant_terrace_print.py','"Layer0"','{','    shader "shaders/complex.shader"',
              '    F_SPECULAR "1"',f'    TextureColor "{texture}"',
              '    TextureNormal "materials/default/default_normal.tga"',
              f'    TextureRoughness "[{rough} {rough} {rough} 0]"',
              '    TextureAmbientOcclusion "materials/default/default_ao.tga"',
              f'    g_vColorTint "{tint}"','    g_flMetalness "0"','    g_flModelTintAmount "1"']
        if cutout:
            text.extend(['    F_ALPHA_TEST "1"',f'    TextureTranslucency "{RESOURCE}/sprigs_mask.png"',
                         '    g_flAlphaTestReference "0.39"','    g_flAntiAliasedEdgeStrength "1"'])
        (where/(name+".vmat")).write_text("\n".join(text+["}",""]),newline="\n")
    vmat("stationery",RESOURCE+"/terrace_print.png",.7)
    vmat("sprigs",RESOURCE+"/sprigs.png",.72,cutout=True)
    vmat("porcelain","materials/default/default_color.tga",.24,"[0.90 0.88 0.82 1]")
    vmat("celadon","materials/default/default_color.tga",.32,"[0.18 0.36 0.35 1]")


if __name__=="__main__":
    materials(DEST)
