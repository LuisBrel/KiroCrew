"""YouTube's outbound redirect wrapper belongs outside the browser read choices."""

from pathlib import Path
import sys

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/personal-crew/scripts'
sys.path.insert(0, str(SCRIPTS))
import laya_ego_executor as executor


@pytest.mark.parametrize('wrapped', [
    'https://www.youtube.com/redirect?q=https%3A%2F%2Fexample.org',
    'https://youtube.com/%72edirect/?event=channel_description',
    'https://m.youtube.com/watch/../redirect?event=channel_description',
])
def test_youtube_redirect_is_refused_before_any_navigation(wrapped):
    def browser(*args, **kwargs):
        raise AssertionError('The outbound redirect reached the browser')

    with pytest.raises(ValueError, match='outbound redirect'):
        executor.execute('Read the linked page.', wrapped, browser=browser)


def test_youtube_choices_keep_watch_links_but_exclude_outbound_redirects():
    video = {'text': 'Visible public video', 'href': 'https://www.youtube.com/watch?v=abcdefghijk'}
    redirect = {'text': 'Publisher website', 'href': 'https://www.youtube.com/redirect?q=https%3A%2F%2Fexample.org'}
    assert executor.link_candidates([redirect, video], 'www.youtube.com') == [
        {'label': video['text'], 'href': video['href']}
    ]
    assert executor.public_url('https://youtube-example.org/redirect') == 'https://youtube-example.org/redirect'
