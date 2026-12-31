"""A map with all natural wonders of the ruleset, each among land it can be found in: python showcase.py <folder> writes scene.txt, play.orders and moment.orders for scripts/map3d-camera.sh there."""
import json
import math
import os
import random
import sys

os.chdir(sys.argv[1])
random.seed(4)
W=[ # name, base, ring terrains (6 neighbours cycle), wider base
("Uluru","Desert",["Plains","Desert","Plains","Desert","Plains","Desert Hill"],"Desert"),
("Grand Mesa","Plains",["Plains Hill","Plains","Tundra","Plains Hill","Plains","Plains"],"Plains"),
("Mount Fuji","Grassland",["Grassland","Grassland Forest","Plains","Grassland","Grassland Hill","Grassland"],"Grassland"),
("Mount Kailash","Tundra",["Tundra Hill","Mountain","Tundra Hill","Tundra","Tundra","Tundra Hill"],"Tundra"),
("Mount Sinai","Desert",["Desert","Mountain","Desert Hill","Desert","Desert","Desert Hill"],"Desert"),
("Sri Pada","Grassland",["Grassland Jungle","Grassland Hill","Grassland Jungle","Grassland","Grassland Hill","Grassland Jungle"],"Grassland"),
("Cerro de Potosi","Plains",["Plains Hill","Mountain","Plains Hill","Plains","Plains","Plains Hill"],"Plains"),
("Krakatoa","Ocean",["Coast"]*6,"Ocean"),
("Rock of Gibraltar","Grassland",["Mountain","Coast","Coast","Coast","Coast","Grassland"],"Coast"),
("Barringer Crater","Desert",["Desert","Desert Hill","Desert","Desert","Desert","Plains"],"Desert"),
("Old Faithful","Plains",["Mountain","Plains Forest","Plains Hill","Plains","Tundra Forest","Plains Hill"],"Plains"),
("El Dorado","Plains",["Grassland Jungle","Grassland Jungle","Grassland Hill","Plains","Plains","Grassland Jungle"],"Grassland"),
("Fountain of Youth","Plains",["Grassland Forest","Grassland Hill","Grassland","Plains","Grassland","Grassland Forest"],"Grassland"),
("Great Barrier Reef","Ocean",["Coast","Coast","Coast","Ocean","Coast","Ocean"],"Ocean"),
]
cols,rows,sx,sy=6,3,6,8
out=["size %d %d Grassland"%(cols*sx+4,rows*sy+4)]
places={}
allc=[]
for i,(n,base,ring,wide) in enumerate(W):
    c=(i%cols)*sx-cols*sx//2+sx//2; r=(i//cols)*sy-rows*sy//2+sy//2
    places[n]=(c,r); allc.append((c,r,n,base,ring,wide))
def xz(c,r): return (c*1.5, r*1.7320508+( .8660254 if c%2 else 0))
for c in range(-cols*sx//2-2,cols*sx//2+2):
    for r in range(-rows*sy//2-2,rows*sy//2+2):
        x,z=xz(c,r)
        best=min(allc,key=lambda a:(xz(a[0],a[1])[0]-x)**2+(xz(a[0],a[1])[1]-z)**2)
        bx,bz=xz(best[0],best[1]); d=((bx-x)**2+(bz-z)**2)**.5
        if d<.1: t=best[3]+" "+best[2].replace(" ","_")
        elif d<2: t=best[4][int(((math.degrees(math.atan2(z-bz,x-bx))+360)%360)//60)]
        else:
            t=best[5]; q=random.random()
            if t not in("Ocean","Coast"):
                if q<.12: t+=" Hill"
                elif q<.22 and t in("Plains","Grassland","Tundra"): t+=" Forest"
        out.append(f"terrain {c} {r} {t}")
open("scene.txt","w").write("\n".join(out)+"\n")
here = os.getcwd()
short = lambda n: n.replace(" ", "").replace("'", "")
open("play.orders", "w").write("\n".join(["reveal", "bare"] + [f"shot {here}/{short(n)}-play.png {c} {r} 1.0" for n, (c, r) in places.items()]) + "\n")
open("moment.orders", "w").write("\n".join(["reveal"] + [f"moment {here}/{short(n)}-moment.png {c} {r}" for n, (c, r) in places.items()]) + "\n")
