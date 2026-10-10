"""Regression checks for the final review-delivery boundary."""
import copy
import importlib.util
from pathlib import Path
import pytest
from tools.listening_practice import validate, inspect_saved_audio

ROOT = Path(__file__).resolve().parents[1]


def load_lab(name):
    path = ROOT / 'knowledge/python-zero-to-ai/implementation-labs' / (name + '.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('field,value', [('id', []), ('id', 12), ('title', None),
    ('gist', {}), ('pronunciation', []), ('pronunciation', {'focus': 17})])
def test_bad_listening_metadata_returns_findings_not_crashes(field, value):
    import json
    data = json.loads((ROOT / 'knowledge/german-a1-b2/listening-studios.json').read_text())
    studios = copy.deepcopy(data['studios'])
    studios[0][field] = value
    assert validate(studios)


@pytest.mark.parametrize('field,value', [('evidence', []), ('question', []), ('reason', True)])
def test_invalid_question_text_is_reported(field, value):
    import json
    studios = json.loads((ROOT / 'knowledge/german-a1-b2/listening-studios.json').read_text())['studios']
    studios[0]['questions'][0][field] = value
    assert validate(studios)


def test_saved_audio_record_requires_object():
    with pytest.raises(ValueError, match='object'):
        inspect_saved_audio('<script id="learning-audio-data" type="application/json">[]</script>')


@pytest.mark.parametrize('ids', [[], [0, 0]])
def test_empty_or_duplicate_shard_ids_fail(ids):
    import numpy as np
    lab = load_lab('distributed_gradient')
    with pytest.raises(ValueError, match='nonempty and unique'):
        lab.reduce_gradients([], expected_ids=ids, weights=np.zeros(2), version=0)


def test_scalar_shard_fails_with_domain_error():
    lab = load_lab('distributed_gradient')
    with pytest.raises(ValueError, match='shape'):
        lab.shard_gradient((0, 3, [1], [0], 0))
