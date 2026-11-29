"""One set of visual placement, asset and identity checks for both build routes."""
from __future__ import annotations
from tools.annotated_teaching import reading_blocks
from tools.visual_assets import visual_issues


def checks(package, base_dirs=None, *, portable=False):
    errors=[]; seen=set(); candidates=[]
    if package.get('orientation_visual'): candidates.append((package['orientation_visual'],None))
    for unit in package.get('units',[]):
        candidates.extend((v,None) for v in unit.get('visuals',[]))
        for section in unit.get('sections',[]):
            candidates.extend((v,section) for v in section.get('visuals',[]))
            for studio in section.get('learning_studios',[]):
                candidates.extend((v,None) for v in studio.get('visuals',[]))
    for reference in package.get('reference_sections',[]):
        for lesson in reference.get('lessons',[]):
            candidates.extend((v,None) for v in lesson.get('visuals',[]))
    for spec, section in candidates:
        if not isinstance(spec,dict): errors.append('Visual must be an object');continue
        identifier=spec.get('id','')
        if identifier in seen: errors.append('Duplicate visual id across document scopes: '+str(identifier))
        seen.add(identifier)
        errors.extend(visual_issues(spec, portable=portable))
        if package.get('meta',{}).get('visual_design')=='illustrated-learning-v2':
            for field in ('question','answer'):
                if not isinstance(spec.get(field),str) or not spec[field].strip():
                    errors.append('Visual '+str(identifier)+' needs an interpretation '+field)
        if 'placement' in spec:
            place=spec['placement']
            if not isinstance(place,dict) or section is None:
                errors.append('Placement requires a section reading block: '+str(identifier));continue
            field=place.get('field'); index=place.get('after_block')
            if field not in {'summary','explanation','deep_dive'} or type(index) is not int:
                errors.append('Invalid visual placement: '+str(identifier));continue
            try:
                if not 0<=index<len(reading_blocks(section,field)):raise ValueError('index outside source blocks')
            except (ValueError,TypeError,AttributeError) as exc:
                errors.append('Unresolved visual placement '+str(identifier)+': '+str(exc))
        if spec.get('kind')=='image_asset' and base_dirs:
            from tools.visual_image_assets import locate
            try: locate(spec,base_dirs)
            except (OSError,ValueError) as exc: errors.append(str(exc))
    return errors
