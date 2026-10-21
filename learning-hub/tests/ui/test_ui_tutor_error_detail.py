"""A refused tutor call shows the server's own reason, not just "not ready".

Every 409 from the gateway used to render as the same sentence, so an unprepared
install (three admission refusals with distinct texts) was indistinguishable from
a genuine setup step. These pin the extraction and its bounds: no reason is
invented, a missing reason keeps the old copy, and a long internal string is
flattened and capped.
"""
import json
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]


def url(rel):
    return (LH / rel).resolve().as_uri()


def imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps(url(rel))};" for name, rel in pairs)


def test_ui_tutor_409_carries_the_server_reason(run_node):
    out = run_node(imports(('c', 'ui/app/chat.mjs')) + r"""
const base = 'The tutor for this course is not ready yet.';
const body = Object.assign(new Error('request failed'), {status: 409, body: {status: 'blocked', error: 'Course MCP launch command changed'}});
const cause = Object.assign(new Error('HTTP 409: {"status":"blocked","error":"Course native mode name does not match its registered member"}'), {status: 409});
const wrapped = Object.assign(new Error('Something went wrong on the Learning Hub server.'), {status: 409, cause});
const bare = Object.assign(new Error('request failed'), {status: 409});
const long = Object.assign(new Error('x'), {status: 409, detail: 'A'.repeat(400)});
console.log(JSON.stringify({
  body: c.tutorError(body),
  cause: c.tutorError(wrapped),
  bare: c.tutorError(bare),
  longLength: c.serverReason(long).length,
  multiline: c.serverReason({status: 409, error: 'first line\n\n  second   line'}),
  missing: c.serverReason({status: 409}),
  nonRefusal: c.tutorError(Object.assign(new Error('denied'), {status: 403})),
  basePrefix: base,
}));
""")
    assert 'Course MCP launch command changed' in out['body']
    assert out['body'].startswith(out['basePrefix'])
    assert 'Course native mode name does not match its registered member' in out['cause']
    assert 'not ready yet' in out['cause']
    assert out['bare'].startswith(out['basePrefix'])
    assert 'Course' not in out['bare'] and out['bare'].count('(') == 0
    assert out['longLength'] == 240
    assert out['multiline'] == 'first line second line'
    assert out['missing'] == ''
    assert out['nonRefusal'] and 'Course' not in out['nonRefusal']


def test_ui_server_reason_ignores_an_unparsable_message(run_node):
    out = run_node(imports(('c', 'ui/app/chat.mjs')) + r"""
console.log(JSON.stringify({
  broken: c.serverReason({status: 409, cause: new Error('HTTP 409: {not json')}),
  numeric: c.serverReason({status: 409, cause: new Error('409')}),
  object: c.serverReason({status: 409, response: {error: 'Tutor is responding; wait before sending another message'}}),
}));
""")
    assert out['broken'] == ''
    assert out['numeric'] == ''
    assert out['object'].startswith('Tutor is responding')
