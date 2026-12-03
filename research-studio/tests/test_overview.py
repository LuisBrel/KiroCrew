"""Render the lifecycle card from a project snapshot through the production ESM."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which('node')
PRESENTATION = (Path(__file__).resolve().parents[1] / 'ui/presentation.mjs').as_uri()


@pytest.mark.skipif(not NODE, reason='Node is unavailable to render the workspace.')
def test_investigation_flow_links_counts_and_follow_up():
    script = r"""
import {overview} from '%s';
const steps = [{title: 'First checkpoint'}, {title: 'Review <sources>'}];
const jobs = [
  {status: 'queued'}, {status: 'cancelling'}, {status: 'paused'}, {status: 'interrupted'},
  {status: 'interrupted', resolution: {confirmed_stopped: true}},
];
const live = overview({
  project: {phase: 1}, steps, records: kind => kind === 'job' ? jobs : [],
  snapshot: {record_counts: {document: 24, source: 25, protocol: 1, run: 3, job: 26, manuscript: 2}},
});
const complete = overview({
  project: {phase: steps.length}, steps, records: kind => kind === 'protocol' ? [{}] : [],
  snapshot: {},
});
console.log(JSON.stringify({live, complete}));
""" % PRESENTATION
    result = subprocess.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, check=True, timeout=60)
    html = json.loads(result.stdout)
    card_start = '<section class="rs-card rs-investigation-flow">'
    assert re.search(r'</section>\s*' + card_start, html['live'].split('rs-overview-hero', 1)[1])
    card = html['live'].split(card_start, 1)[1].split('</section>', 1)[0]
    assert '<h2>Investigation flow &amp; follow-up</h2>' in card
    stages = re.findall(r'<li>\s*<h3>(.*?)</h3>(.*?)</li>', card, re.S)
    assert [title for title, _ in stages] == [
        'Question &amp; Sources', 'Method &amp; Design', 'Experiments &amp; Runs', 'Manuscript',
    ]
    assert [re.findall(r'data-jump="(\w+)"', body) for _, body in stages] == [
        ['documents', 'evidence'], ['methods'], ['experiments', 'runs'], ['manuscript'],
    ]
    for (_, body), counts in zip(stages, (
        '24 documents · 25 sources', '1 protocol · 0 investigations',
        '3 execution records · 26 research jobs', '2 manuscript revisions',
    ), strict=True):
        assert counts in body
    assert '<h3>Next follow-up</h3>' in card
    assert '<strong>Review &lt;sources&gt;</strong>' in card
    assert '2 active jobs · 1 uncertain job' in card
    assert 'latest 5 of 26 jobs' in card
    assert 'data-jump="practice">Review prerequisites' in card
    assert '1 protocol · 0 investigations' in html['complete']
    assert 'Guided checkpoints complete.' in html['complete']
    assert 'Your next checkpoint is' not in html['complete']
    assert 'uncertain job' not in html['complete']
