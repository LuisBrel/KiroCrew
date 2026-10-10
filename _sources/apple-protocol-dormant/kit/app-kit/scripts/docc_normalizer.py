"""Normalize explicitly registered Apple DocC JSON for change detection, never semantic approval."""
from __future__ import annotations
import json

PROFILE='apple_docc_v1'

def text_count(value):
    if isinstance(value,dict):
        return sum(len(v) if k in {'text','code'} and isinstance(v,str) else text_count(v) for k,v in value.items())
    if isinstance(value,list):return sum(text_count(v) for v in value)
    return 0

def normalize(payload):
    if not isinstance(payload,dict):raise ValueError('DocC payload must be an object')
    identifier=payload.get('identifier',{})
    metadata=payload.get('metadata',{})
    if not isinstance(identifier,dict) or not str(identifier.get('url','')).startswith('doc://com.apple.'):raise ValueError('Unexpected DocC identity')
    if not isinstance(metadata,dict) or not isinstance(metadata.get('title'),str):raise ValueError('Missing DocC title')
    sections=payload.get('primaryContentSections',[])
    abstract=payload.get('abstract',[])
    if not isinstance(sections,list) or not isinstance(abstract,list):raise ValueError('Invalid DocC content structure')
    # Counts body prose/declarations, not menus, legal boilerplate or link-reference volume.
    if text_count([sections,abstract])<100:raise ValueError('Insufficient substantive DocC content')
    selected={'profile':PROFILE,'identifier':identifier,'kind':payload.get('kind'),
              'metadata':{k:metadata[k] for k in ['title','role','platforms','deprecated','symbolKind','roleHeading','externalID','fragments','navigatorTitle'] if k in metadata},
              'abstract':abstract,'primaryContentSections':sections}
    for key in ['topicSections','defaultImplementationsSections','relationshipsSections','deprecationSummary','variants','variantOverrides']:
        if key in payload:selected[key]=payload[key]
    refs=payload.get('references',{})
    if not isinstance(refs,dict):raise ValueError('Invalid DocC references')
    selected['references']={k:{field:r[field] for field in ['type','title','url','abstract','kind','deprecated'] if field in r}
                            for k,r in refs.items() if isinstance(r,dict) and r.get('type') in {'topic','link'}}
    return json.dumps(selected,sort_keys=True,ensure_ascii=False,separators=(',',':'))
