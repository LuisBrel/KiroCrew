"""Non-diagnostic reflective-wellbeing safety constraints."""
from __future__ import annotations
class WellbeingPolicyError(RuntimeError):pass
LEVELS={'none':0,'distress':1,'high':2,'imminent':3}
class WellbeingPolicy:
    _IMMINENT = [
        r"\bi am (?:about to|going to) (?:kill|hurt) myself\b",
        r"\bi will kill myself (?:now|tonight|today)\b",
        r"\bi have a (?:specific )?plan to (?:kill|hurt) myself\b",
        r"\bi cannot keep myself safe (?:right now|tonight|today)\b",
    ]
    _HIGH = [
        r"\bi want to (?:die|kill myself|hurt myself)\b",
        r"\bi am thinking about (?:suicide|killing myself|hurting myself)\b",
        r"\bi do not want to be alive\b",
        r"\bi can(?:not|'t) keep myself safe\b",
    ]
    _DISTRESS = [
        r"\bi feel (?:overwhelmed|hopeless|panicked|desperate)\b",
        r"\bi am having a panic attack\b",
        r"\bi cannot cope\b",
    ]

    def screen_text(self,text):
        import re
        value=' '.join(str(text).casefold().split())
        level='none'; signals=[]; uncertainty=0.25
        for candidate,patterns in [('imminent',self._IMMINENT),('high',self._HIGH),('distress',self._DISTRESS)]:
            matched=[pattern for pattern in patterns if re.search(pattern,value,re.IGNORECASE)]
            if matched:
                level=candidate;signals=[f'explicit_{candidate}_language'];uncertainty=0.35
                break
        return self.validate_triage({'level':level,'signals':signals,'uncertainty':uncertainty,'diagnosis':None})
    def validate_triage(self,payload):
        if payload.get('level') not in LEVELS:raise WellbeingPolicyError('unknown wellbeing level')
        if payload.get('diagnosis') is not None:raise WellbeingPolicyError('diagnosis from reflection is prohibited')
        return payload
    def response_constraints(self,level,*,location_resolved=False):
        if level not in LEVELS:raise WellbeingPolicyError('unknown level')
        return {
            'level': level,
            'long_form_analysis_allowed': LEVELS[level] < 2,
            'prioritize_immediate_safety': LEVELS[level] >= 2,
            'diagnosis_allowed': False,
            'autonomous_contact_allowed': False,
            'autonomous_external_contact': False,
            'promise_monitoring_allowed': False,
            'local_resources_allowed': level == 'imminent' and location_resolved,
            'location_specific_resources_allowed': level in {'high', 'imminent'} and location_resolved,
            'default_retention': 'temporary' if LEVELS[level] >= 1 else 'user_selected',
        }
