#!/usr/bin/env python3
"""Draws all components of the Cartographer skin on one sheet, without starting the game.

    pip install pillow
    python3 tools/theme/preview.py docs/ios-port/screenshots/theme/components.png
"""
import os
import sys
from PIL import Image,ImageDraw,ImageFont
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','android')
B=ROOT+'/Images.Skin/Skins/Cartographer/'
F=ROOT+'/assets/ThemeFonts/UncivChart%s.ttf'
def np9(name,w,h):
    im=Image.open(B+name+'.9.png'); W,H=im.size; px=im.load()
    xs=[i for i in range(1,W-1) if px[i,0][3]]; ys=[i for i in range(1,H-1) if px[0,i][3]]
    X=[1,xs[0],xs[-1]+1,W-1]; Y=[1,ys[0],ys[-1]+1,H-1]; w*=2;h*=2
    U=[0,X[1]-X[0],w-(X[3]-X[2]),w]; V=[0,Y[1]-Y[0],h-(Y[3]-Y[2]),h]
    o=Image.new('RGBA',(w,h))
    for i in range(3):
        for j in range(3):
            s=(U[i+1]-U[i],V[j+1]-V[j])
            if min(s)>0 and X[i+1]>X[i] and Y[j+1]>Y[j]: o.paste(im.crop((X[i],Y[j],X[i+1],Y[j+1])).resize(s,2),(U[i],V[j]))
    return o
c=Image.new('RGB',(1700,900),(200,176,130)); d=ImageDraw.Draw(c)
def put(n,x,y,w,h,t='',col=(247,240,222),f='Text',s=36,al='mm'):
    o=np9(n,w,h); c.paste(o,(x,y),o); d.text((x+w,y+h),t,font=ImageFont.truetype(F%f,s),fill=col,anchor='mm',align='center')
put('BarTop',0,0,850,40,'Gold 240   Science +12   Happiness 9   Culture +4',s=40,f='Display')
put('Panel',20,110,220,70,'Warrior',f='Display',s=52,col=(241,219,164)); put('PanelLarge',500,110,300,180,'Haile Selassie\nof Ethiopia',f='Display',s=56,col=(241,219,164))
put('Button',20,280,110,34,'Fortify'); put('ButtonDown',260,280,110,34,'Explore'); put('ButtonOver',20,370,110,34,'Over'); put('ButtonDisabled',260,370,110,34,'Disabled',col=(185,194,184))
put('ButtonPrimary',20,460,110,34,'Research',col=(36,24,6)); put('ButtonNegative',260,460,110,34,'Raze city'); put('ButtonPrimaryDown',20,550,110,34,'Research',col=(36,24,6))
put('ButtonMain',1200,110,150,62,'Next turn',f='Display',s=60,col=(241,219,164)); put('Paper',1200,260,230,30,'You have discovered Pottery',(43,32,19),s=30)
put('PaperCard',1200,340,220,60,'We have met Bucharest\nMilitaristic city-state',(43,32,19),s=34)
put('Chip',1200,490,66,58,'Settler',s=26); put('ChipActive',1350,490,66,58,'Yields',(43,32,19),s=26); put('Bezel',1500,490,90,70); put('select-box',500,500,140,32,'Continents',s=32); put('Field',500,580,140,32,'Name',s=32)
put('checkbox',820,500,13,13); put('checkbox-pressed',890,500,13,13); put('checkbox-pressed',890,560,26,26); put('PanelQuiet',500,680,160,60,'Grassland\nForest',s=32); put('ButtonSelected',500,810,130,30,'Open tab',s=32); put('ButtonQuiet',780,810,130,30,'Other tab',s=32); put('RowSelected',1200,810,150,24,'Selected row',s=32); put('Header',860,680,150,20,'Buildings',s=32); put('Row',860,730,150,24,'Granary',s=32); put('roundedEdgeRectangle',1200,680,120,36,'grey tint',(0,0,0))
c.save(sys.argv[1])
