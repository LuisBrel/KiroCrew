"""The bounded listening editorial record must stay bound to its actual source."""
import json
from pathlib import Path
from tools.listening_practice import inventory_hash, validate

ROOT=Path(__file__).resolve().parents[1]

def test_listening_review_hash_and_scope_are_honest():
    studios=json.loads((ROOT/'knowledge/german-a1-b2/listening-studios.json').read_text())['studios']
    record=json.loads((ROOT/'knowledge/completeness/listening-editorial-review-20260907.json').read_text())
    assert not validate(studios)
    # This dated review covered the original eight. Later exercises have separate evidence.
    studios = [s for s in studios if s["id"] in record["reviewed_studio_ids"]]
    assert record['studios_sha256']==inventory_hash(studios)
    assert set(record['reviewed_studio_ids'])=={s['id'] for s in studios}
    assert record['questions_checked']==sum(len(s['questions']) for s in studios)==24
    assert record['human_audio_reviewed'] is False
    assert record['level_placement_officially_calibrated'] is False
    assert len(record['changes'])==3
    for change in record['changes']:
        before,after=change['before'],change['after']
        assert before['transcript']==after['transcript']
        assert [q['correct'] for q in before['questions']]==[q['correct'] for q in after['questions']]
    assert len(record['replaced_review_history'])==18
    assert all(r['replacement_id']!=r['retired_claim']['id'] for r in record['replaced_review_history'])
