from playwright.sync_api import expect

from test_chat_tutor import assert_clean, boot


BLOCK = (
    '<lh-check type="numeric">\n'
    '  <function>f(x) = x^2 - 4</function>\n'
    '  <interval>-1, 3</interval>\n'
    '  <question>Find the signed integral.<br>Then find the geometric area.</question>\n'
    '  <submit>Reply with both numbers.</submit>\n'
    '  <answer>REVEAL-ONLY-ANSWER</answer>\n'
    '  <feedback_correct>REVEAL-ONLY-FEEDBACK</feedback_correct>\n'
    '</lh-check>'
)


def test_completed_legacy_check_becomes_readable_ungraded_chat_practice(harness, tmp_path):
    examples = [
        ('Ask me a new exercise and wait.', f'Try this one.\n\n{BLOCK}\n\nI’ll wait for your attempt.', 'stop'),
        ('Show me the XML source.', BLOCK, 'stop'),
        ('How should I recognize an example?', f'```xml\n{BLOCK}\n```', 'stop'),
        ('Show the quoted answer.', '> ' + BLOCK.replace('\n', '\n> '), 'stop'),
        ('Write another exercise.', BLOCK, 'length'),
    ]
    rows = []
    for question, answer, reason in examples:
        seq = len(rows)
        rows.extend([
            {'role': 'user', 'seq': seq + 1, 'content': question},
            {'role': 'assistant', 'seq': seq + 2, 'content': answer, 'meta': {'turn_stats': {'stop_reason': reason}}},
            {'role': 'done', 'seq': seq + 3},
        ])
    context, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    practice = replies.nth(0)
    expect(practice.get_by_text('Practice in chat', exact=True)).to_be_visible()
    for part in ('f(x)', '-1, 3', 'Find the signed integral.', 'Then find the geometric area.',
                 'Reply with both numbers.', 'I’ll wait for your attempt.'):
        expect(practice).to_contain_text(part)
    assert 'REVEAL-ONLY' not in practice.inner_text() and '<lh-check' not in practice.inner_text()
    expect(practice.locator('[data-part="check-host"]')).to_have_count(0)
    for index in range(1, len(examples)):
        expect(replies.nth(index)).to_contain_text('<lh-check')
        expect(replies.nth(index).get_by_text('Practice in chat', exact=True)).to_have_count(0)
    assert_clean(context)


def test_json_check_recovers_choices_without_exposing_the_answer_or_rewriting_source(harness, tmp_path):
    check = '''```json
{
  "course_id": "sql-databases",
  "type": "lh-check",
  "mode": "mcq",
  "question": "How many joined rows remain?",
  "choices": ["One row", "Two rows", "Zero rows"],
  "correct_index": 2,
  "feedback": "REVEAL-ONLY-FEEDBACK"
}
```'''
    subject_json = '```json\n{"widget": {"type": "lh-check", "correct_index": 2}}\n```'
    examples = [
        ('Give me a question and wait.', f'Try this one.\n\n{check}'),
        ('Show me the raw JSON source.', check),
        ('Show the widget settings.', subject_json),
    ]
    rows = []
    for question, answer in examples:
        seq = len(rows)
        rows.extend([
            {'role': 'user', 'seq': seq + 1, 'content': question},
            {'role': 'assistant', 'seq': seq + 2, 'content': answer, 'meta': {'turn_stats': {'stop_reason': 'stop'}}},
            {'role': 'done', 'seq': seq + 3},
        ])
    context, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    practice = replies.nth(0)
    expect(practice.get_by_text('Practice in chat', exact=True)).to_be_visible()
    for part in ('How many joined rows remain?', 'A. One row', 'B. Two rows', 'C. Zero rows',
                 'Reply in chat with your choice.'):
        expect(practice).to_contain_text(part)
    assert 'correct_index' not in practice.inner_text() and 'REVEAL-ONLY-FEEDBACK' not in practice.inner_text()
    expect(practice.locator('[data-part="check-host"], pre')).to_have_count(0)
    for index in (1, 2):
        expect(replies.nth(index).locator('pre')).to_contain_text('correct_index')
    assert_clean(context)


def test_incomplete_json_check_is_held_back_while_streaming(harness, tmp_path):
    opening = 'Try this one.\n\n```json\n{"type": "lh-check", "correct_index": 2,'
    rows = [
        {'role': 'user', 'seq': 1, 'content': 'Give me a question and wait.'},
        {'role': 'streaming', 'seq': 2, 'content': opening},
    ]
    context, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    reply = page.locator('#lh-panel-tutor .lh-log li[data-role="streaming"]')
    expect(reply).to_contain_text('Preparing a practice question.')
    assert 'correct_index' not in reply.inner_text()
    assert_clean(context)
