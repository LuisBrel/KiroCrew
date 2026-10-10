"""Explicit, bounded projections of research records sent to a model.

Raw execution streams, code, learning assessments and credentials are not research
context. A projection preserves source IDs and a hash of the original, and names
any truncation so a model is never told it inspected the whole underlying record.
"""
from .common import digest

_FIELDS = {
    'agent_read':('source_id','document_id','document_hash','page','text','text_sha256','truncated','original_characters','access'),
    'passage':('document_id','source_id','document_text_hash','page','start','end','quote','interpretation','provenance_check'),
    'feedback':('attempt_id','summary','criteria','next_question','provisional','origin'),
    'note':('content','category'),
    'triage':('claim_id','decision','reason','authority'),
    'source': ('title', 'doi', 'url', 'access', 'passage', 'location', 'limitations', 'retracted','retraction_status', 'verification'),
    'claim': ('statement', 'source_ids', 'run_ids', 'relation', 'limitations', 'verification'),
    'protocol': ('content', 'primary_outcome', 'stopping_rule', 'declared_before_results', 'note'),
    'run': ('tool', 'status', 'synthetic', 'input', 'output', 'code_sha256', 'environment', 'limitations'),
    'investigation': ('type', 'content', 'source_ids', 'limitations', 'verification'),
    'report': ('title', 'content', 'limitations', 'status'),
}


def projection(record: dict) -> dict:
    result = {'id': record['id'], 'kind': record['kind'], 'original_record_hash': digest(record)}
    truncated = []
    omitted = []

    def bound(value, path):
        if isinstance(value, str) and len(value) > 8000:
            truncated.append(path)
            return value[:8000]
        if isinstance(value, list) and len(value) > 30:
            omitted.append(path)
            return {'omitted_array_length': len(value)}
        if isinstance(value, dict):
            out = {}
            for key, item in value.items():
                if key in ('code', 'stdout', 'stderr', 'execution', 'dataset_csv'):
                    omitted.append(path + '.' + key)
                else:
                    out[key] = bound(item, path + '.' + key)
            return out
        if isinstance(value, list):
            return [bound(item, path + '[]') for item in value]
        return value

    for key in _FIELDS.get(record['kind'], ()):
        if key in record:
            result[key] = bound(record[key], key)
    result['context_limits'] = {'truncated_fields': truncated, 'omitted_fields': omitted}
    return result
