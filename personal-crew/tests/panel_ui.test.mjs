// Node built-in test runner, no packages: `node --test tests/panel_ui.test.mjs`.
// Keeps the page's inline channel check in step with backend/channels.py
// (tests/test_panel_backend.py runs this file when node is on PATH).
import test from 'node:test';
import assert from 'node:assert/strict';
import {parseChannel, errMsg} from '../ui/panel.mjs';

const CID = 'UC2WmuBuFq6gL08QYG-JjXKw';

test('accepted channel forms', () => {
  const cases = {
    'youtube.com/@intheworldofai': {handle: '@intheworldofai'},
    'https://www.youtube.com/@intheworldofai': {handle: '@intheworldofai'},
    'https://m.youtube.com/@intheworldofai': {handle: '@intheworldofai'},
    'http://youtube.com/@intheworldofai/videos': {handle: '@intheworldofai'},
    'HTTPS://WWW.YOUTUBE.COM/@TwoMinutePapers?si=abc': {handle: '@TwoMinutePapers'},
    ['www.youtube.com/channel/' + CID]: {channel_id: CID},
    ['https://www.youtube.com/channel/' + CID + '/featured']: {channel_id: CID},
    '  @ai.explained-official_x  ': {handle: '@ai.explained-official_x'},
    [CID]: {channel_id: CID},
    'https://www.youtube.com/%40intheworldofai': {handle: '@intheworldofai'},
  };
  for (const [raw, want] of Object.entries(cases)) assert.deepEqual(parseChannel(raw), want, raw);
});

test('refused channel input carries a reason', () => {
  const bad = ['', '   ', null, '@ab', '@' + 'a'.repeat(31), '@bad handle', '@bad/handle', 'UC123', 'x'.repeat(301),
    'https://youtube.com.evil.test/@x', 'https://notyoutube.com/@abc', 'https://www.youtube.com/',
    'https://www.youtube.com/c/Foo', 'https://www.youtube.com/user/foo', 'https://www.youtube.com/watch?v=abc',
    'https://www.youtube.com/shorts/abc', 'https://u:p@www.youtube.com/@abc', 'https://www.youtube.com:8443/@abc',
    'javascript:alert(1)', 'ftp://youtube.com/@abc', 'file:///etc/passwd', 'https://www.youtube.com/channel/UCshort',
    'youtube.com/@abc\nx', 'https://www.youtube.com/@abc def'];
  for (const raw of bad) {
    const r = parseChannel(raw);
    assert.ok(r.error && !r.handle && !r.channel_id, String(raw));
  }
});

test('server error messages are shown, not the wrapper', () => {
  assert.equal(errMsg(new Error('API 409: {"error":"@x is already in your list.","code":"duplicate"}')), '@x is already in your list.');
  assert.equal(errMsg(new Error('API 500: plain text')), 'plain text');
  assert.equal(errMsg(new Error('network down')), 'network down');
});
