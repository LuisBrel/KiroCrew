"""Private LibreOffice rendering settings; no system fonts or user preferences change.

Word retains Aptos metadata. Headless review uses LibreOffice's bundled Carlito
and Liberation Mono to avoid arbitrary serif fallback when Aptos is unavailable.
The renderer records this substitution because pagination can differ in Word.
No font files are copied or redistributed.
"""
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

PROFILE_VERSION='sans-review-v1'
FONT_SUBSTITUTIONS={'Aptos':'Carlito','Aptos Display':'Carlito','Aptos Mono':'Liberation Mono'}
OOR='http://openoffice.org/2001/registry'


def initialize_profile(profile: Path) -> None:
    user=Path(profile)/'user';user.mkdir(parents=True,exist_ok=True)
    root=Element('oor:items',{'xmlns:oor':OOR,'xmlns:xs':'http://www.w3.org/2001/XMLSchema','xmlns:xsi':'http://www.w3.org/2001/XMLSchema-instance'})
    item=SubElement(root,'item',{'oor:path':'/org.openoffice.Office.Common/Font/Substitution'})
    prop=SubElement(item,'prop',{'oor:name':'Replacement','oor:op':'fuse'})
    SubElement(prop,'value').text='true'
    item=SubElement(root,'item',{'oor:path':'/org.openoffice.Office.Common/Font/Substitution/FontPairs'})
    for index,(source,target) in enumerate(FONT_SUBSTITUTIONS.items()):
        node=SubElement(item,'node',{'oor:name':f'LearningReview{index}','oor:op':'replace'})
        for name,value in {'ReplaceFont':source,'SubstituteFont':target,'Always':'true','OnScreenOnly':'false'}.items():
            prop=SubElement(node,'prop',{'oor:name':name,'oor:op':'fuse'})
            SubElement(prop,'value').text=value
    (user/'registrymodifications.xcu').write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n'+tostring(root,encoding='utf-8'))
