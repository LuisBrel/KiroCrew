"""Spatial teaching scenes with editable vector output and exact synthetic geometry.

These are deliberately small original examples. They do not depict benchmark
results, real identities, or measured model performance.
"""
from __future__ import annotations
from pathlib import Path

SCENE_KINDS = {'neural_network', 'segmentation', 'unet', 'detection', 'tracking'}


def render_scene(spec: dict, stem: Path) -> None:
    from tools.visual_assets import Canvas, INK, ACCENT, PAPER, WARM
    kind=spec['kind']
    c=Canvas(height=650)
    if kind=='neural_network':
        xs=[140,440,740,1040]
        counts=[3,4,4,2]
        positions=[]
        for x,count in zip(xs,counts):
            ys=[180+i*(340/(count-1)) for i in range(count)]
            positions.append([(x,y) for y in ys])
        for first,second in zip(positions,positions[1:]):
            for x,y in first:
                for xx,yy in second:c.line([(x+24,y),(xx-24,yy)],fill='#C8BBAF',width=2)
        for layer in positions:
            for x,y in layer:
                c.draw.ellipse((x-25,y-25,x+25,y+25),fill=WARM,outline=ACCENT,width=3)
                c.svg.append(f'<circle cx="{x}" cy="{y}" r="25" fill="{WARM}" stroke="{ACCENT}" stroke-width="3"/>')
        for x,label in zip(xs,['Inputs','Hidden layer','Hidden layer','Outputs']):
            c.text(x,60,label,width=270,size=29,bold=True,center=True)
        c.text(600,585,'Connections carry learned weights; each unit also has an activation rule.',width=1080,size=26,center=True)
    elif kind=='segmentation':
        labels=['Image regions','Semantic mask','Instance mask']
        fills=[('#A7B39A','#A7B39A'),('#D66A1F','#D66A1F'),('#D66A1F','#4B776D')]
        for i,(label,pair) in enumerate(zip(labels,fills)):
            x=35+i*395
            c.text(x+170,45,label,width=350,size=28,bold=True,center=True)
            c.rect((x,120,x+345,470),fill='#EFECE7',outline=INK)
            c.rect((x+38,175,x+135,385),fill=pair[0],outline=INK)
            c.rect((x+195,220,x+295,420),fill=pair[1],outline=INK)
            if i==1:
                c.text(x+86,260,'A',width=60,size=40,bold=True,center=True,fill=PAPER)
                c.text(x+245,300,'A',width=60,size=40,bold=True,center=True,fill=PAPER)
            if i==2:
                c.text(x+86,260,'1',width=60,size=40,bold=True,center=True,fill=PAPER)
                c.text(x+245,300,'2',width=60,size=40,bold=True,center=True,fill=PAPER)
        c.text(600,535,'Same semantic class does not mean the same object instance.',width=1100,size=30,center=True)
    elif kind=='unet':
        # A conceptual three-resolution encoder-decoder, not a claimed exact architecture.
        left=[(70,110,285,115),(160,285,245,115),(260,460,220,115)]
        right=[(845,110,285,115),(795,285,245,115),(720,460,220,115)]
        for i,(x,y,w,h) in enumerate(left):c.node(x,y,w,h,['Fine features','Coarser context','Deep context'][i])
        for i,(x,y,w,h) in enumerate(right):c.node(x,y,w,h,['Pixel prediction','Refine locations','Decode context'][i])
        for a,b in zip(left,left[1:]):
            x,y,w,h=a;xx,yy,ww,hh=b;c.line([(x+w/2,y+h),(xx+ww/2,yy)],arrow=True)
        c.line([(480,517),(720,517)],arrow=True)
        for a,b in zip(right[::-1],right[-2::-1]):
            x,y,w,h=a;xx,yy,ww,hh=b;c.line([(x+w/2,y),(xx+ww/2,yy+hh)],arrow=True)
        for a,b in zip(left[:2],right[:2]):
            x,y,w,h=a;xx,yy,ww,hh=b;c.line([(x+w,y+h/2),(xx,yy+hh/2)],fill='#4B776D',arrow=True,dashed=True)
            c.text((x+w+xx)/2,y+h/2-40,'Skip: same resolution',width=xx-x-w-30,size=24,center=True)
        c.text(600,35,'Encoder → context → decoder, with resolution-matched skips',width=1120,size=28,bold=True,center=True)
        c.text(600,610,'Dashed skip links carry localization information across the network.',width=1100,size=24,center=True)
    elif kind=='detection':
        c.rect((60,70,1140,570),fill='#F1EEE8',outline=INK)
        c.rect((200,190,450,460),fill='#A7B39A',outline='#A7B39A')
        c.rect((700,170,940,420),fill='#B8B1A7',outline='#B8B1A7')
        c.rect((175,165,475,485),fill=PAPER,outline=ACCENT)
        # Redraw the synthetic objects inside the demonstration boxes.
        c.rect((200,190,450,460),fill='#A7B39A',outline='#A7B39A')
        c.rect((675,145,965,445),fill=PAPER,outline=ACCENT)
        c.rect((700,170,940,420),fill='#B8B1A7',outline='#B8B1A7')
        c.text(175,110,'Object A: class + box',width=370,size=27,bold=True)
        c.text(675,90,'Object B: class + box',width=400,size=27,bold=True)
        c.text(600,605,'Boxes localize instances; they do not specify every foreground pixel.',width=1120,size=25,center=True)
    elif kind=='tracking':
        for i in range(3):
            x=35+i*395
            c.text(x+170,45,f'Frame {i+1}',width=300,size=28,bold=True,center=True)
            c.rect((x,120,x+345,485),fill='#F1EEE8',outline=INK)
            ox=x+40+i*65;oy=310-i*40
            c.rect((ox,oy,ox+90,oy+105),fill='#D66A1F',outline=INK)
            c.text(ox+45,oy-45,'ID 7',width=120,size=25,bold=True,center=True)
            if i:
                previous=(x+85+(i-1)*65,362-(i-1)*40)
                c.line([previous,(ox+45,oy+52)],fill='#4B776D',width=4,arrow=True)
        c.text(600,545,'The identity persists while image position changes.',width=1080,size=29,bold=True,center=True)
        c.text(600,580,'Arrows show displacement from the previous frame, not measured physical velocity.',width=1100,size=24,center=True)
    else:
        raise ValueError(f'Unknown spatial scene: {kind}')
    c.save(stem)
    return [{'stem':stem,'minimum_font_px':min(c.text_sizes)}]
