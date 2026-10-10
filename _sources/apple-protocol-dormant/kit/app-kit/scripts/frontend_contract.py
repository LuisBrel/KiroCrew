#!/usr/bin/env python3
"""Targeted static design regressions. Not Swift compilation, an accessibility audit or visual approval."""
from __future__ import annotations
import json,re
from pathlib import Path
from kitlib import KIT_ROOT,load
from generate_design_tokens import generate

REQUIRED_SCENARIOS={'phone_light','phone_dark','largest_text','ipad_narrow','ipad_wide','rtl_long_text','reduce_transparency','increase_contrast','reduce_motion','voiceover','older_os','liquid_glass'}
REQUIRED_SCREENS={'jobs','job_detail','new_job','observation','report_preview','backup_restore','upgrade','settings','design_gallery'}
REQUIRED_DOCS=['DESIGN_BRIEF','DESIGN_SYSTEM','LIQUID_GLASS','SCREEN_STATES','ADAPTIVE_INPUT','ACCESSIBILITY','PERFORMANCE','VISUAL_REVIEW','ICONS_AND_LAUNCH']

def validate(root=KIT_ROOT):
    bad=[]
    try:
        if not generate(root,check=True):bad.append('Design token Swift output drifted')
        tokens=load(root/'design/tokens.json')
        if tokens['layout']['minimumHitTarget']<44:bad.append('Project minimum target was reduced without contract change')
        if tokens['material_policy']['content']!='semantic opaque surfaces by default':bad.append('Content material policy changed')
        matrix=load(root/'design/review-matrix.json');ids=[s['id'] for s in matrix['required_scenarios']]
        if set(ids)!=REQUIRED_SCENARIOS or len(ids)!=len(set(ids)):bad.append('Visual scenarios missing/duplicate/unknown')
        if not {'critical','major'}<=set(matrix['blocking_severity']):bad.append('Blocking visual severity relaxed')
        screens=load(root/'design/screen-contracts.json')['screens'];names=[s['id'] for s in screens]
        if set(names)!=REQUIRED_SCREENS or len(names)!=len(set(names)):bad.append('Screen contract missing/duplicate/unknown')
        gates={g['id'] for g in load(root/'compliance/release-gates.json')['gates']}
        for s in screens:
            if not s.get('states') or len(s['states'])!=len(set(s['states'])):bad.append('Missing/duplicate states: '+s['id'])
            if set(s['gate_ids'])-gates:bad.append('Unknown screen gate '+s['id'])
            if s['implemented'] not in {'partial_in_memory_demo','debug_reference_only','not_implemented','implemented'}:bad.append('Unknown implementation status')
        for doc in REQUIRED_DOCS:
            if not (root/f'docs/design/{doc}.md').is_file():bad.append('Missing design guide '+doc)
        registry={s['name']:s for s in load(root/'.agents/registry.json')['skills']}
        for name in ['design-system','liquid-glass','visual-quality']:
            if name not in registry or registry[name]['workflow']!='workflows/16_PREMIUM_FRONTEND.md':bad.append('Missing frontend workflow route '+name)
        if not (root/'workflows/16_PREMIUM_FRONTEND.md').is_file():bad.append('Missing design loop')
        glass=(root/'starter/AppleApp/DesignSystem/FBGlassActions.swift').read_text(encoding='utf-8')
        if 'if #available(iOS 26.0, *)' not in glass or '.buttonStyle(.glass)' not in glass or '.buttonStyle(.bordered)' not in glass:bad.append('Liquid Glass availability/fallback contract missing')
        gallery=(root/'starter/AppleApp/Debug/DesignGallery.swift').read_text(encoding='utf-8')
        if not gallery.startswith('#if DEBUG\n') or not gallery.rstrip().endswith('#endif'):bad.append('Gallery must be Debug-only')
        if 'Synthetic content.' not in gallery or 'gallery.warning' not in gallery:bad.append('Gallery honesty label missing')
        app=(root/'starter/AppleApp/FieldBriefApp.swift').read_text(encoding='utf-8')
        debug=app.find('#if DEBUG');launch=app.find('--design-gallery');otherwise=app.find('#else',debug)
        if not debug<launch<otherwise or 'ContentView().environmentObject(store)' not in app[otherwise:]:bad.append('Debug gallery launch route improperly scoped')
        ui=(root/'starter/Tests/FieldBriefUITests/DesignQualityTests.swift').read_text(encoding='utf-8')
        if 'performAccessibilityAudit()' not in ui or 'XCTAttachment(screenshot:' not in ui:bad.append('Native design/audit test missing')
        for p in (root/'starter/AppleApp').rglob('*.swift'):
            text=p.read_text(encoding='utf-8');code=re.sub(r'//[^\n]*','',text)
            if re.search(r'\.(glassEffect|buttonStyle\(\.glass)',code) and p.name!='FBGlassActions.swift':bad.append('Custom glass outside reviewed controls: '+p.name)
            if 'UIScreen.main.bounds' in code:bad.append('Global screen sizing: '+p.name)
            if '.minimumScaleFactor(' in code:bad.append('Text shrinking requires explicit review: '+p.name)
    except (KeyError,TypeError,ValueError,OSError) as exc:bad.append('Frontend contract: '+str(exc))
    return bad
if __name__=='__main__':
    e=validate();print(json.dumps({'static_frontend_contract':'FAIL' if e else 'PASS','errors':e,'native_or_visual_approval':False},indent=2));raise SystemExit(1 if e else 0)
