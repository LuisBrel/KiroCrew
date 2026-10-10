"""Calculated illustrations of equations already present in the CV contract."""
from __future__ import annotations
import math


def apply(sections:dict):
    camera=sections['1.2'];frequency=sections['2.2']
    x=[float(i) for i in range(20,141,2)]
    fov={'id':'CV-READING-FOV','kind':'plot','title':'Sensor width and focal length jointly set the angle',
         'purpose':'Make the two-variable field-of-view relationship visible, not just verbal.',
         'caption':'Calculated distant-object, centred rectilinear approximation: horizontal angle = 2 arctan(sensor width / (2 × focal length)). Curves are theoretical, not camera measurements.',
         'alt_text':'Both curves narrow as focal length increases. At a fixed focal length the wider sensor has the wider angle. The relationship is not exactly linear.',
         'x_label':'Focal length (mm)','y_label':'Horizontal field of view (degrees)',
         'series':[{'label':str(width)+' mm sensor width','x':x,'y':[math.degrees(2*math.atan(width/(2*f))) for f in x]} for width in (36,24)],
         'question':'With focal length held fixed, which curve has the wider field of view, and why?',
         'answer':'The 36 mm sensor-width curve. The larger ratio a/(2f) produces a larger angle under the stated model.',
         'source_refs':camera['source_refs']}
    positions=[i/20 for i in range(161)]
    phase={'id':'CV-READING-PHASE','kind':'plot','title':'The same frequency can have a different phase',
           'purpose':'Separate repetition rate from alignment in the Fourier lesson.',
           'caption':'Calculated sinusoids with period 4 pixels and equal amplitude; the second has a phase shift of π/2. Dense samples draw the analytic curves, not an image acquisition experiment.',
           'alt_text':'Both curves repeat twice across eight pixels with the same amplitude, but their peaks occur at different positions because the phase differs.',
           'x_label':'Position (pixels)','y_label':'Intensity variation (arbitrary units)',
           'series':[{'label':label,'x':positions,'y':[math.sin(2*math.pi*t/4+phi) for t in positions]} for label,phi in [('Phase 0',0),('Phase π/2',math.pi/2)]],
           'question':'Which property changed: amplitude, frequency, or phase?',
           'answer':'Phase changed. Both signals keep the same amplitude and four-pixel period; their alignment differs.',
           'source_refs':frequency['source_refs']}
    for section,visual in ((camera,fov),(frequency,phase)):
        current=section.setdefault('visuals',[])
        index=next((i for i,v in enumerate(current) if v['id']==visual['id']),None)
        if index is None: current.append(visual)
        else: current[index]=visual
