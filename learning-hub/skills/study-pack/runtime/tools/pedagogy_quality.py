"""Reject circular teaching boilerplate; retain valid concept-specific material."""
from __future__ import annotations
import re

SCAFFOLD_FIELDS=('intuition','why_it_matters','connections','recognition','method_selection','considerations','exam_notes')
GENERIC_PREFIXES=(
    'Start with this mental anchor from the retained lesson:',
    'This lesson matters because it supports:', 'Curriculum position —',
    'Use this section within its unit learning route.',
    'Use this section when a task directly asks you to',
    'Use this section when the task matches its recognition cue.',
    'Use the authored procedure for stepwise application;',
    'Use the comparison table “',
    'Identify what the task asks for and the representation or evidence you actually have.',
    'State the assumptions, conventions, units, register, or boundary conditions that the retained lesson makes relevant',
    'For an explain task, state the concept, mechanism, application condition',
    'For a compare task, use the same dimensions for every alternative',
    'Use this lesson when the communicative goal is:',
    'Treat this lesson as a real communication task:',
    'Choose vocabulary and grammar patterns that match the stated communicative goal;',
    'Use the grammar paradigm for controlled form;',
    'Use the dialogue as a model of interaction, then change the speaker',
)


def is_generic(value) -> bool:
    return isinstance(value,str) and any(value.strip().startswith(p) for p in GENERIC_PREFIXES)


def clean_generated_scaffolds(section:dict) -> list[dict]:
    """Remove only recognized generated templates, not original explanatory prose."""
    removed=[]
    for field in SCAFFOLD_FIELDS:
        value=section.get(field)
        if isinstance(value,str) and is_generic(value):
            removed.append({'field':field,'text':value});section.pop(field)
        elif isinstance(value,list):
            keep=[]
            for item in value:
                if is_generic(item):removed.append({'field':field,'text':item})
                else:keep.append(item)
            if keep:section[field]=keep
            elif value:section.pop(field,None)
    return removed


def issues(section:dict) -> list[str]:
    result=[]
    for field in SCAFFOLD_FIELDS:
        value=section.get(field)
        if any(is_generic(v) for v in (value if isinstance(value,list) else [value])):
            result.append('Generic/circular teaching scaffold in '+field)
    if not str(section.get('summary','')).strip():
        result.append('A concept-specific lesson needs its central idea')
    # Legacy contracts express depth as structured grammar, definitions, worked
    # reasoning or dialogues; requiring a duplicate prose field loses that design.
    teaching = any(section.get(k) for k in ('explanation','deep_dive','definitions',
        'paradigms','grammar_paradigms','dialogues','worked_examples','procedure','knowledge_gate'))
    if not teaching and len(str(section.get('summary','')).split()) < 45:
        result.append('Lesson needs substantive explanation or structured teaching, not just a title/summary')
    return result


def report(package:dict) -> dict:
    sections=[s for u in package.get('units',[]) for s in u.get('sections',[])]
    return {'generic_scaffolds':[{'section':s['number'],'issues':issues(s)} for s in sections if issues(s)],
            'sections':len(sections),
            'curated_notes':sum(bool(s.get('teaching_note_provenance')) for s in sections),
            'content_review_remaining':[s['number'] for s in sections if not s.get('teaching_note_provenance')],
            'policy':'A missing optional callout is reported honestly, not filled with a tautology. Presence is not proof of teaching quality.'}


ANSWER_SUPPORT_FIELDS = ('answer_explanation', 'answer_example', 'common_mistake')

def answer_support_report(package: dict) -> dict:
    """Check explanatory structure, never certify understanding or factual truth.

    Legacy answers remain readable. New authoring may require support globally,
    or a migrated task may require it individually. No filler is synthesized.
    """
    tasks = []
    def walk(value, path=''):
        if isinstance(value, dict):
            if 'answer' in value and ('question' in value or 'problem' in value):
                tasks.append((path, value))
            elif all(key in value for key in ('question', 'options', 'correct')):
                # Listening choices store the answer as an option index. Their
                # ordinary rationale does not replace the strict support fields.
                tasks.append((path, value))
            elif ('expression' in value and 'meaning' in value) or ('prediction' in value and 'expected_stdout' in value):
                # These objects generate recall/prediction tasks in the guide.
                tasks.append((path, value))
            for key, item in value.items():
                if key not in ('grounding', 'reading_views', 'meta'):
                    walk(item, path + '/' + str(key))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                walk(item, path + '/' + str(i))
    walk(package)
    errors, missing = [], []
    global_required = package.get('meta', {}).get('answer_support_required', False)
    if type(global_required) is not bool:
        errors.append('meta.answer_support_required must be a boolean')
    def plain(value):
        return ' '.join(re.sub(r'[*_`]', '', value).casefold().split())
    for path, task in tasks:
        required = task.get('explanation_required', False)
        if type(required) is not bool:
            errors.append(path + ': explanation_required must be a boolean')
        steps = task.get('steps', [])
        reasoned_example = bool(task.get('question') and len(steps) >= 2 and all(
            isinstance(step, dict) and str(step.get('reason', '')).strip()
            and str(step.get('work', '')).strip() for step in steps))
        direct_answer = task.get('answer', '')
        options, correct = task.get('options'), task.get('correct')
        if 'answer' not in task and isinstance(options, list) and type(correct) is int and 0 <= correct < len(options):
            direct_answer = options[correct]
        absent = []
        for field in ANSWER_SUPPORT_FIELDS:
            value = task.get(field)
            if field in task and (not isinstance(value, str) or not value.strip()):
                errors.append(path + '/' + field + ': must be a nonempty string')
            if field != 'common_mistake' and not reasoned_example and (not isinstance(value, str) or not value.strip()):
                absent.append(field)
            if isinstance(value, str) and value.strip():
                if is_generic(value) or plain(value) == plain(str(direct_answer)):
                    errors.append(path + '/' + field + ': needs distinct teaching, not a repeated answer or generic scaffold')
        if absent:
            missing.append({'path': path, 'id': task.get('id'), 'missing': absent})
            if global_required is True or required is True:
                errors.append(path + ': explained answer requires ' + ', '.join(absent))
    return {'tasks': len(tasks), 'supported_tasks': len(tasks)-len(missing),
            'missing_support': missing, 'errors': errors,
            'policy': 'Structure only. Reasons, examples, correctness and teaching clarity still need source and reader review.'}
