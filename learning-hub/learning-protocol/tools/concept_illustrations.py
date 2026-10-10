"""Original explanatory illustrations: spatial evidence, not decorative box lists.

All scenes are explicit synthetic teaching models. The stated simplifications
are part of their captions; no measured outcome is fabricated.
"""
from __future__ import annotations
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# matplotlib is imported only when a scene is drawn: KINDS (and so the validator, which
# imports it through tools.visual_assets) must stay importable on a host without matplotlib.
KINDS = {'eye_optics', 'sampling_grid', 'acquisition_comparison', 'frequency_pair',
         'room_prepositions', 'case_roles', 'stack_frames', 'data_split', 'metric_grid', 'cafe_menu', 'sample_comparison'}
INK='#221B16'; ORANGE='#C8613A'; SAGE='#426D5B'; GOLD='#A5751E'; PEARL='#FCF8F3'; PLUM='#72566F'


def pyplot():
    """Headless (Agg) pyplot, imported on first draw; raises ModuleNotFoundError without matplotlib."""
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    return plt


def _text(ax,x,y,text,size=10,ha='center',**kw):
    return ax.text(x,y,text,ha=ha,va='center',fontsize=max(11,size),color=INK,**kw)


def _arrow(ax,a,b,colour=ORANGE):
    from matplotlib.patches import FancyArrowPatch
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='->',mutation_scale=13,lw=1.7,color=colour))


def _box(ax,x,y,w,h,label,fill=PEARL):
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fill,edgecolor=ORANGE,linewidth=1.4))
    _text(ax,x+w/2,y+h/2,label)


def _card():
    image=Image.new('L',(280,240),35); d=ImageDraw.Draw(image)
    d.rounded_rectangle((55,20,225,220),radius=12,fill=235)
    # A dark diamond and bars stand in for a rank symbol, not a copyrighted card scan.
    d.polygon([(140,60),(188,120),(140,180),(92,120)],fill=35)
    d.rectangle((73,40,89,46),fill=35);d.rectangle((73,54,89,60),fill=35)
    for y in (185,193,201): d.line((115,y,172,y),fill=215,width=2)
    return image


def render(spec:dict,stem:Path):
    plt=pyplot()
    from matplotlib.patches import Ellipse, Rectangle, Arc
    kind=spec['kind']; fig=plt.figure(figsize=(7.1,4.0),layout='constrained')
    ax=fig.add_subplot(111);ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    if kind=='eye_optics':
        # Cross section is schematic. No ray trace or clinical anatomy is claimed.
        ax.add_patch(Ellipse((.32,.60),.48,.55,fill=False,edgecolor=INK,lw=2))
        ax.add_patch(Arc((.10,.60),.13,.32,theta1=90,theta2=270,color=SAGE,lw=3))
        ax.add_patch(Ellipse((.19,.60),.045,.20,facecolor='#F8E7D9',edgecolor=ORANGE,lw=2))
        ax.plot([.145,.145],[.69,.81],color=INK,lw=3);ax.plot([.145,.145],[.39,.51],color=INK,lw=3)
        ax.add_patch(Arc((.32,.60),.46,.52,theta1=-70,theta2=70,color=SAGE,lw=4))
        _arrow(ax,(.01,.60),(.14,.60));_arrow(ax,(.215,.69),(.53,.60));_arrow(ax,(.215,.51),(.53,.60))
        _text(ax,.07,.92,'Cornea',9);_arrow(ax,(.07,.89),(.08,.72),SAGE)
        _text(ax,.16,.28,'Pupil: opening',9);_arrow(ax,(.16,.32),(.145,.58),SAGE)
        _text(ax,.23,.92,'Lens',9);_arrow(ax,(.23,.89),(.19,.71),SAGE)
        _text(ax,.54,.94,'Retina',9);_arrow(ax,(.54,.90),(.54,.70),SAGE)
        _arrow(ax,(.57,.60),(.69,.60));_box(ax,.71,.47,.27,.25,'Neural signals\n→ interpretation')
        _text(ax,.35,.08,'Optical capture ≠ recognition',12,fontweight='bold')
        _text(ax,.77,.17,'Camera analogy:\noptics → sensor → software',9)
    elif kind=='sampling_grid':
        colours={'R':'#F5D7CC','G':'#DCE8D9','B':'#DDE6F0'}
        for r in range(4):
            for c in range(4):
                symbol=[['R','G'],['G','B']][r%2][c%2]
                x=.05+c*.095;y=.18+(3-r)*.15
                ax.add_patch(Rectangle((x,y),.09,.145,facecolor=colours[symbol],edgecolor=INK,lw=.7))
                _text(ax,x+.045,y+.072,symbol,11)
        _text(ax,.235,.91,'Raw colour-filter mosaic',11,fontweight='bold')
        _arrow(ax,(.45,.49),(.56,.49));_text(ax,.51,.65,'Estimate\nmissing\nchannels',9)
        for channel,label in enumerate(['R plane','G plane','B plane']):
            x=.60+channel*.125;y=.30
            ax.add_patch(Rectangle((x,y),.105,.39,facecolor=['#F5D7CC','#DCE8D9','#DDE6F0'][channel],edgecolor=INK))
            _text(ax,x+.0525,y+.19,label.replace(' ', '\n'),9)
        _text(ax,.76,.91,'Reconstructed colour',11,fontweight='bold')
        _text(ax,.5,.04,'A raw photosite is not three independently measured RGB values.',10)
    elif kind=='acquisition_comparison':
        raw=_card(); variants=[raw,raw.filter(ImageFilter.GaussianBlur(7)),Image.eval(raw,lambda p:min(255,p*4))]
        for i,(image,title) in enumerate(zip(variants,['Detail retained','Defocus blur','Clipped bright region'])):
            x=.015+i*.333
            ax.imshow(np.array(image),cmap='gray',vmin=0,vmax=255,extent=(x,x+.30,.27,.85),aspect='auto')
            _text(ax,x+.15,.95,title,10,fontweight='bold')
        _text(ax,.5,.13,'Inspect the actual model input before blaming the classifier.',11,fontweight='bold')
        _text(ax,.5,.035,'Synthetic patch; display processing illustrates information loss.',9)
    elif kind=='frequency_pair':
        xs=np.linspace(0,1,512,endpoint=False)
        for i,frequency in enumerate((3,15)):
            row=(.5+.45*np.sin(2*math.pi*frequency*xs));stripe=np.repeat(row[None,:],60,axis=0)
            y=.57 if i==0 else .13
            ax.imshow(stripe,cmap='gray',vmin=0,vmax=1,extent=(.07,.93,y,y+.23),aspect='auto')
            _text(ax,.5,y+.31,f'{frequency} cycles across the same width',11,fontweight='bold')
        _text(ax,.5,.035,'Higher spatial frequency means more rapid variation, not more objects.',9)
    elif kind=='room_prepositions':
        for i,(caption,destination) in enumerate([('Wo?  Das Buch liegt auf dem Tisch.',False),('Wohin?  Ich lege es auf den Tisch.',True)]):
            x=.06+i*.49
            # Table drawn in elevation to make top/on relation explicit.
            ax.plot([x,x+.36],[.40,.40],color=INK,lw=4)
            for leg in (x+.04,x+.32):ax.plot([leg,leg],[.15,.40],color=INK,lw=3)
            if destination:
                ax.add_patch(Rectangle((x+.02,.70),.12,.06,facecolor='#F8E7D9',edgecolor=ORANGE))
                _arrow(ax,(x+.13,.67),(x+.21,.49))
            ax.add_patch(Rectangle((x+.15,.405),.12,.055,facecolor='#F8E7D9',edgecolor=ORANGE))
            _text(ax,x+.18,.92,'Destination → accusative' if destination else 'Location → dative',10,fontweight='bold')
            _text(ax,x+.18,.045,caption.replace('  ','\n'),9)
        _text(ax,.5,.98,'Spatial use only; motion alone is not the case rule.',9)
    elif kind=='case_roles':
        for x,label,detail in [(.05,'Lea','subject'),(.39,'dem Kind','recipient'),(.73,'das Buch','thing given')]:
            _box(ax,x,.48,.22,.24,label);_text(ax,x+.11,.35,detail,10)
        # Roles connect to the verb; no misleading recipient-to-item transfer arrow.
        for x in (.16,.50,.84): _arrow(ax,(.50,.81),(x,.74))
        _text(ax,.5,.90,'Lea gibt dem Kind das Buch.',15,fontweight='bold')
        _text(ax,.5,.17,'The verb geben links the giver, recipient and item.\nThese roles explain this example, not every German verb.',11)
    elif kind=='stack_frames':
        _box(ax,.05,.17,.34,.21,'Module: rate = 2')
        _box(ax,.05,.44,.34,.21,'price(3): quantity = 3')
        _box(ax,.05,.71,.34,.21,'subtotal(3): local = 6')
        _arrow(ax,(.41,.81),(.60,.81));_text(ax,.77,.81,'return 6',12)
        _arrow(ax,(.60,.76),(.60,.55));_text(ax,.79,.55,'caller resumes',11)
        _arrow(ax,(.60,.50),(.60,.29));_text(ax,.79,.29,'module receives 6',11)
        _text(ax,.5,.045,'A call has local state; a returned value is not a printed message.',10)
    elif kind=='data_split':
        groups=[(.04,.31,'Train','fit parameters'),(.36,.23,'Validation','choose settings'),(.60,.35,'Final test','evaluate once')]
        for x,w,title,caption in groups:
            _box(ax,x,.43,w,.30,title);_text(ax,x+w/2,.31,caption,9)
        _text(ax,.5,.92,'Split before learning preprocessing',14,fontweight='bold')
        _arrow(ax,(.195,.42),(.195,.36));_arrow(ax,(.195,.26),(.195,.10));_text(ax,.43,.13,'Training mean → transform every split\nNo fitting on validation or test values',10)
    elif kind=='metric_grid':
        table=[['8 true positives','2 false positives'],['4 false negatives','16 true negatives']]
        for r in range(2):
            for c in range(2):
                _box(ax,.20+c*.32,.18+(1-r)*.29,.31,.28,table[r][c])
        _text(ax,.35,.88,'Actually positive',10);_text(ax,.67,.88,'Actually negative',10)
        _text(ax,.02,.61,'Predicted\npositive',9,ha='left');_text(ax,.02,.32,'Predicted\nnegative',9,ha='left')
        _text(ax,.5,.045,'Precision = 8/(8+2); recall = 8/(8+4). Counts are synthetic.',10)
    elif kind=='cafe_menu':
        ax.add_patch(Rectangle((.06,.08),.88,.84,facecolor=PEARL,edgecolor=ORANGE,lw=2))
        _text(ax,.50,.85,'CAFÉ · FIKTIVE SPEISEKARTE',13,fontweight='bold')
        for i,(label,price) in enumerate([('Kaffee','3,00 €'),('Tee','2,50 €'),('Kuchen','4,00 €')]):
            y=.67-i*.22
            if i<2:
                ax.add_patch(Rectangle((.14,y-.06),.09,.10,facecolor='#F8E7D9',edgecolor=ORANGE,lw=1.5))
                ax.add_patch(Arc((.24,y-.005),.05,.07,theta1=-90,theta2=90,color=ORANGE,lw=1.5))
                ax.plot([.12,.25],[y-.07,y-.07],color=ORANGE,lw=1.5)
            else:
                ax.add_patch(Rectangle((.14,y-.06),.12,.08,facecolor='#F8E7D9',edgecolor=ORANGE,lw=1.5))
                ax.plot([.14,.26],[y-.01,y-.01],color=GOLD,lw=2)
            _text(ax,.44,y,label,13);_text(ax,.78,y,price,13,fontweight='bold')
    elif kind=='sample_comparison':
        for group,(count,positive) in enumerate([(20,12),(40,24)]):
            x0=.05+group*.49
            _text(ax,x0+.20,.91,f'Kurs {"A" if group==0 else "B"}: {positive} von {count}',12,fontweight='bold')
            for i in range(count):
                x=x0+(i%5)*.07;y=.78-(i//5)*.073
                ax.add_patch(Ellipse((x+.035,y),.043,.043,facecolor=ORANGE if i<positive else PEARL,edgecolor=INK,lw=.6))
            _text(ax,x0+.20,.09,'60 %',15,fontweight='bold')
        _text(ax,.50,.02,'Fiktive Daten: gleicher Anteil, unterschiedliche absolute Zahlen.',9)
    else:
        plt.close(fig);raise ValueError('Unknown concept illustration: '+kind)
    from tools.visual_layout import check_figure_text
    try:
        check_figure_text(fig)
        fig.savefig(stem.with_suffix('.png'),dpi=190,metadata={'Software':'Learning Protocol'})
        fig.savefig(stem.with_suffix('.svg'),metadata={'Date':None,'Creator':'Learning Protocol'})
    finally:
        plt.close(fig)
    return [{'stem':stem,'minimum_font_px':11*190/72}]
