from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/briefing/scripts'))
import run_brief
import compose_brief

HTML = '''<html><head><title>Rust context generic programming and trait implementations</title></head>
<body><article><p>Context generic programming selects trait implementations per context at compile time on stable Rust. This makes it possible to use multiple implementations in different contexts.</p></article></body></html>'''


def _item():
    return {'title': 'Rust context generic programming and trait implementations',
            'summary': 'Comments', 'source_ref': 'https://example.org/post'}


def test_local_fallback_preserves_numeric_and_input_gates():
    primary = mock.Mock()
    primary.why_it_matters.return_value = 'The attack killed 14 people.'
    fallback = mock.Mock()
    fallback.source_excerpt.return_value = 'Officials said the attack killed eight people and damaged the embassy.'
    item = {'title': 'Attack damaged an embassy',
            'summary': 'Officials said the attack killed eight people and damaged the embassy.'}
    counts = compose_brief.curate_news([item], primary, fallback_curator=fallback,
                                      fallback_model='inkling-2-mini-oq4e-mtp')
    assert counts == {'model': 1, 'summary': 0, 'none': 0}
    assert item['why_requested_model'] == 'inkling-2-mini-oq4e-mtp'
    assert item['why'] == fallback.source_excerpt.return_value
    assert item['why_kind'] == 'source_excerpt'
    import render_brief_artifact
    rows = render_brief_artifact._news_rows({'news': [item]}, None)
    assert rows[0]['why_requested_model'] == item['why_requested_model']
    from datetime import datetime, timezone
    card = render_brief_artifact._news_row(rows[0], datetime.now(timezone.utc))
    assert 'Source excerpt selected with Inkling; verify source' in card
    assert 'Why it matters:' not in card
    fallback.source_excerpt.reset_mock()
    short = _item()
    compose_brief.curate_news([short], None, fallback_curator=fallback,
                              fallback_model='inkling-2-mini-oq4e-mtp')
    fallback.source_excerpt.assert_not_called()
    assert short['why_source'] == 'none'
    assert 'why_requested_model' not in short
    fallback.source_excerpt.return_value = 'The attack hit diplomatic sites.'
    rejected = {'title': 'Attack damaged an embassy',
                'summary': 'Officials said the attack killed eight people and damaged the embassy.'}
    compose_brief.curate_news([rejected], None, fallback_curator=fallback,
                              fallback_model='inkling-2-mini-oq4e-mtp')
    assert rejected['why_source'] == 'none'
    assert 'why_requested_model' not in rejected
    assert compose_brief.verified_source_excerpt('Officials reported damage.', 'Officials reported damage') == 'Officials reported damage.'
    assert compose_brief.verified_source_excerpt('Officials reported damage.', 'Officials reported damage...') is None
    assert compose_brief.verified_source_excerpt('reported damage.', 'Officials reported damage.') is None


def test_strict_fallback_never_selects_another_model():
    from engine.brief.curate import LocalCurator
    fallback = LocalCurator(base_url='http://127.0.0.1:8199/v1', model='inkling-2-mini-oq4e-mtp',
                            api_key='not-needed', strict_model=True)
    with mock.patch.object(fallback, '_available_models', return_value=['other-model']):
        assert not fallback.available()
        import pytest
        with pytest.raises(ValueError):
            fallback._resolved_model()
    with mock.patch.object(fallback, '_available_models', return_value=['inkling-2-mini-oq4e-mtp']), \
         mock.patch.dict('os.environ', {'STUDIO_CURATOR_MODEL': 'other-model'}):
        assert fallback.available()
        assert fallback._resolved_model() == 'inkling-2-mini-oq4e-mtp'
    fallback.close()


def test_short_summary_gets_quarantined_source_context_without_changing_history():
    item = _item()
    with mock.patch('backend.article_reader._fetch_once', return_value=(HTML, item['source_ref'], b'', None)), \
         mock.patch('engine.brief.pipeline._quarantine_item', return_value=mock.Mock(is_flagged=False)) as quarantine:
        run_brief._enrich_research_context([item])
    assert item['summary'] == 'Comments'
    assert item['curation_context_url'] == item['source_ref']
    assert 'compile time' in item['curation_context']
    assert quarantine.call_count == 1
    curator = mock.Mock()
    curator.why_it_matters.return_value = 'It lets Rust developers choose implementations per context.'
    compose_brief.curate_news([item], curator)
    curator.why_it_matters.assert_called_once_with(item['title'], item['curation_context'])
    assert item['why_source'] == 'model'


def test_untrusted_redirect_and_flagged_page_do_not_supply_context():
    for fetched, flagged in [((HTML, 'https://example.org/post', b'', 'https://youtube.com/watch?v=x'), False),
                             ((HTML, 'https://example.org/post', b'', None), True)]:
        item = _item()
        with mock.patch('backend.article_reader._fetch_once', return_value=fetched) as fetch, \
             mock.patch('engine.brief.pipeline._quarantine_item', return_value=mock.Mock(is_flagged=flagged)):
            run_brief._enrich_research_context([item])
        assert 'curation_context' not in item
        assert fetch.call_count == 1


def test_title_mismatch_and_youtube_source_are_never_used():
    item = _item()
    youtube = dict(item, source_ref='https://www.youtube.com/watch?v=abc')
    with mock.patch('backend.article_reader._fetch_once', return_value=(HTML.replace('Rust context generic programming and trait implementations', 'Unrelated page'), item['source_ref'], b'', None)) as fetch:
        run_brief._enrich_research_context([item, youtube])
    assert 'curation_context' not in item
    assert 'curation_context' not in youtube
    assert fetch.call_count == 1


def test_matching_title_with_error_page_is_not_source_context():
    item = _item()
    page = HTML.replace('Context generic programming selects trait implementations per context at compile time on stable Rust. This makes it possible to use multiple implementations in different contexts.', 'There was an error while loading. Please reload this page. ' * 8)
    with mock.patch('backend.article_reader._fetch_once', return_value=(page, item['source_ref'], b'', None)):
        run_brief._enrich_research_context([item])
    assert 'curation_context' not in item


def test_research_publication_requires_a_usable_line_for_every_story():
    result = {'errors': [], 'brief': {'curation': {'model_state': 'ready', 'model': 1},
              'news': [{'why_source': 'model', 'why': 'A complete sentence.'},
                       {'why_source': 'none', 'why': ''}]}}
    assert not run_brief._research_content_complete(result)
    result['brief']['news'][1] = {'why_source': 'summary', 'why': 'It affects users.'}
    assert run_brief._research_content_complete(result)
    result['brief']['news'][0]['why'] = 'The backend now uses'
    assert not run_brief._research_content_complete(result)


def test_extractive_research_rejects_recombined_location_claims():
    primary = mock.Mock()
    primary.source_excerpt.return_value = 'Five people died in a Kyiv neighborhood.'
    summary = 'Officials said five people died across Ukraine after the attack.'
    item = {'title': 'Damage seen in a Kyiv neighborhood', 'summary': summary}
    counts = compose_brief.curate_news([item], primary, source_extractive=True)
    assert counts['none'] == 1
    assert item['why_source'] == 'none'
    primary.source_excerpt.return_value = summary
    compose_brief.curate_news([item], primary, source_extractive=True)
    assert item['why_kind'] == 'source_excerpt'
    result = {'errors': [], 'brief': {'curation': {'model_state': 'ready', 'model': 1,
                'policy': 'source-extractive-v1'}, 'news': [item]}}
    assert run_brief._research_content_complete(result)
    item['why'] = 'Five people died in a Kyiv neighborhood.'
    assert not run_brief._research_content_complete(result)


def test_curator_rejects_an_unfinished_line():
    from engine.brief.curate import LocalCurator
    curator = LocalCurator(base_url='http://localhost', model='test', api_key='test')
    curator._ask = mock.Mock(return_value='The Metal backend now uses')
    assert curator.why_it_matters('title', 'summary') is None
    assert curator._ask.call_args.kwargs['require_complete'] is True
    curator._ask.return_value = 'The backend processes rows differently.'
    assert curator.why_it_matters('title', 'summary')


def test_pending_item_is_visible_as_source_review_not_model_claim():
    import render_brief_artifact
    from datetime import datetime, timezone
    item = {'title': 'Unspecified model', 'summary': 'updated: 2026-11-30',
            'source_ref': 'https://example.org/model', 'why': '', 'why_source': 'none'}
    rows = render_brief_artifact._news_rows({'news': [], 'pending_source_review': [item]}, None)
    assert len(rows) == 1 and rows[0]['pending_source_review']
    text = render_brief_artifact._news_row(rows[0], datetime.now(timezone.utc))
    assert 'Needs source review' in text
    assert 'Why it matters' not in text
    assert 'https://example.org/model' in text
