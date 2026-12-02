import asyncio
import sqlite3
from types import SimpleNamespace

from backend import gateway_routes
from backend import tutor_window_ranks as ranking


OPENING = ('Make a compact leaderboard with a switch between ROW_NUMBER, RANK and DENSE_RANK. '
           'Rows are Iris 93, Bo 88, Dia 88, Ken 81, all in one division. Show the SQL window expressions '
           'and ordering. Break ties alphabetically only where needed for deterministic ROW_NUMBER and display. '
           'Add a checkbox for rank number at most 3 so I can see what the cutoff keeps. If a live panel is '
           'unavailable, give me one self-contained HTML file or code block I can open locally.')
AMENDMENT = ('Now insert Ari at 88 and keep the same cutoff of 3. I need everyone tied at the score of the '
             'person in third place. Using our names and ordering, show which rows each function keeps and tell '
             'me which ranking criterion fits the request.')


def user(content):
    return {'role': 'user', 'content': content}


def test_new_tie_is_sorted_and_ranked_against_the_current_leaderboard():
    initial = ranking.select('sql-databases', OPENING, 'default', 'default')
    amended = ranking.select('sql-databases', AMENDMENT, 'auto', 'default', [user(OPENING)])
    assert initial['cutoff'] == amended['cutoff'] == 3
    assert [row[0] for row in amended['rows']] == ['Iris', 'Ari', 'Bo', 'Dia', 'Ken']
    assert amended['rows'][-1] == ['Ken', 81, 5, 5, 3]
    for spec in (initial, amended):
        with sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE players (name TEXT, score INTEGER)')
            db.executemany('INSERT INTO players VALUES (?, ?)', [row[:2] for row in spec['rows']])
            actual = db.execute('''SELECT *, ROW_NUMBER() OVER (ORDER BY score DESC, name ASC),
                        RANK() OVER (ORDER BY score DESC), DENSE_RANK() OVER (ORDER BY score DESC)
                        FROM players ORDER BY score DESC, name ASC''').fetchall()
        assert spec['rows'] == [list(row) for row in actual]
    direction = ranking.guidance(amended)
    assert '"ROW_NUMBER":["Iris","Ari","Bo"]' in direction
    assert '"RANK":["Iris","Ari","Bo","Dia"]' in direction
    assert '"DENSE_RANK":["Iris","Ari","Bo","Dia","Ken"]' in direction


def test_unrelated_or_ambiguous_leaderboards_stay_out_of_the_native_activity():
    assert not ranking.select('sql-databases', AMENDMENT, 'default', 'default', [user(OPENING), user('Explain a join.')])
    assert not ranking.select('sql-databases', AMENDMENT.replace('Ari', 'Bo'), 'default', 'default', [user(OPENING)])
    assert not ranking.select('sql-databases', AMENDMENT.replace('cutoff of 3', 'cutoff of 4'), 'default', 'default', [user(OPENING)])
    assert not ranking.select('sql-databases', OPENING.replace('one division', 'two divisions'), 'default', 'default')
    assert not ranking.select('sql-databases', OPENING.replace('Iris 93', 'Iris score()'), 'default', 'default')
    assert not ranking.select('python', OPENING, 'default', 'default')


def test_native_tutor_turn_keeps_the_scope_and_computed_edits_on_followup(monkeypatch):
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    slot = SimpleNamespace(key='window-rank-test', messages=[user(OPENING), {'role': 'assistant', 'content': 'Old ranks.'}])
    metadata = {}
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, 'sql-databases', {'course': {'title': 'SQL'}},
        {'id': 'new', 'carry_context': False}, slot, 'default', AMENDMENT, local_source={}, reply_metadata=metadata))
    assert metadata['learningHubWindowRanks']['rows'][-1] == ['Ken', 81, 5, 5, 3]
    assert '<computed_ranking>' in prompt and '"ROW_NUMBER":["Iris","Ari","Bo"]' in prompt
    assert 'outer ORDER BY score DESC, name ASC' in prompt
    assert 'write one complete `html` code block' not in prompt
