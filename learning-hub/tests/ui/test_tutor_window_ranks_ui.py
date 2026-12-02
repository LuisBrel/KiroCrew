import sqlite3

from playwright.sync_api import expect

from backend.tutor_window_ranks import select
from test_chat_tutor import assert_clean, boot


def test_repeated_score_updates_each_operator_and_stays_within_phone_width(harness, tmp_path):
    initial = ('Show a switch for ROW_NUMBER, RANK and DENSE_RANK. Rows are Fran 90, Mo 70, Una 70, Kai 60, '
               'all in one division. Use alphabetical tie-breaker for row number and show ranks at most 3.')
    edit = 'Now add Al at 70 and keep the same cutoff of 3. Show everybody tied at the third-place score.'
    first = {'role': 'user', 'seq': 1, 'content': initial,
             'meta': {'learningHubWindowRanks': select('sql-databases', initial, 'auto', 'default')}}
    second = {'role': 'user', 'seq': 3, 'content': edit,
              'meta': {'learningHubWindowRanks': select('sql-databases', edit, 'auto', 'default', [first])}}
    rows = [first, {'role': 'assistant', 'seq': 2, 'content': 'Select a ranking function.'}, second]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    cards = page.get_by_role('region', name='SQL window ranks')
    expect(cards).to_have_count(2)
    card = cards.last
    method = card.get_by_role('combobox', name='Ranking function')
    toggle = card.get_by_role('checkbox', name='Keep ranks at most 3')
    expect(toggle).to_be_checked()
    expect(card.get_by_role('row', name='Al 70 2')).to_be_visible()
    expect(card.get_by_role('row', name='Una 70 2')).to_be_visible()
    expect(card.get_by_role('row', name='Kai 60 5')).to_have_count(0)
    method.select_option(label='ROW_NUMBER')
    expect(card.get_by_role('row', name='Mo 70 3')).to_be_visible()
    expect(card.get_by_role('row', name='Una 70 4')).to_have_count(0)
    method.select_option(label='DENSE_RANK')
    expect(card.get_by_role('row', name='Kai 60 3')).to_be_visible()
    method.select_option(label='RANK')
    toggle.focus()
    page.keyboard.press('Space')
    expect(card.get_by_role('row', name='Kai 60 5')).to_be_visible()
    card.get_by_text('SQL query', exact=True).click()
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE leaderboard (division, name, score)')
        db.executemany('INSERT INTO leaderboard VALUES (1, ?, ?)', [('Fran', 90), ('Mo', 70), ('Kai', 60), ('Una', 70), ('Al', 70)])
        for label in ('ROW_NUMBER', 'RANK', 'DENSE_RANK'):
            method.select_option(label=label)
            for enabled in (False, True):
                toggle.set_checked(enabled)
                query = card.locator('pre code').inner_text()
                assert query.endswith('ORDER BY score DESC, name ASC;')
                visible = card.locator('tbody tr').evaluate_all('rows => rows.map(row => [...row.cells].map(cell => cell.textContent))')
                assert visible == [[name, str(score), str(rank)] for name, score, rank in db.execute(query)]
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
    assert_clean(ctx)
