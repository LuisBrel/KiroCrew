"""Build the offline German listening exercise from the app's verified audio and catalog."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from html import escape
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

if __package__:
    from .listening_practice import LEVELS, script_hash, validate
else:
    from listening_practice import LEVELS, script_hash, validate


PROTOCOL = Path(__file__).resolve().parents[1]
APP = PROTOCOL.parent / 'ui' / 'app'
CATALOG = PROTOCOL / 'knowledge' / 'german-a1-b2' / 'listening-studios.json'
AUDIO = APP / 'german-listening'
COURSES = ('german', 'german-c1')
INTRO = (
    'Play the recording and answer the questions. Open the transcript whenever you need it. '
    'Answers stay on this page, and reloading clears them.'
)
STYLES = """
  :root { color-scheme: light dark; font-family: system-ui, sans-serif; line-height: 1.55; }
  * { box-sizing: border-box; }
  body { max-width: 52rem; margin: auto; padding: clamp(1rem, 4vw, 3rem); overflow-wrap: anywhere; }
  h1, h2, h3, p { margin-block: 0; }
  h1, h2, h3 { line-height: 1.2; }
  body > header, main, .lh-stack { display: grid; gap: 1rem; min-width: 0; }
  main { margin-top: 1.75rem; }
  footer { margin-top: 2rem; font-size: 0.9rem; }
  nav { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  nav a, button { min-height: 44px; padding: 0.5rem 1rem; font: inherit; }
  nav a { display: inline-flex; align-items: center; }
  .lh-card { border: 1px solid GrayText; border-radius: 0.8rem; padding: clamp(0.85rem, 4vw, 1.5rem); }
  .lh-listening-card:target { outline: 2px solid Highlight; outline-offset: 3px; }
  .listening-level + .listening-level { margin-top: 1rem; }
  legend { padding-inline: 0.4rem; font-weight: 650; }
  .lh-btn { justify-self: start; border: 1px solid currentColor; border-radius: 0.5rem; cursor: pointer; }
  summary { min-height: 44px; padding-block: 0.6rem; cursor: pointer; }
  [data-part=listening-result]:empty { display: none; }
  [data-part=listening-feedback] { margin-top: 0.5rem; }
  audio { display: block; }
"""


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def guide_section_links(course_id: str) -> dict[str, dict[str, str]]:
    """Return canonical section → studio → relative exercise URL for guide packaging."""
    if course_id not in COURSES:
        raise ValueError(f'No German listening collection for {course_id}')
    catalog = read_json(CATALOG)
    return {
        section: {studio: f'listening/index.html#{studio}' for studio in ids}
        for section, ids in catalog['study_locations'][course_id].items()
    }


def listening_members(course_id: str) -> dict[str, bytes]:
    """Create the listening/ members, also usable unchanged in a standalone guide ZIP."""
    catalog = read_json(CATALOG)
    studios = catalog['studios']
    errors = validate(studios)
    if errors:
        raise ValueError('; '.join(errors))
    links = guide_section_links(course_id)
    linked = Counter(studio for links_for_section in links.values() for studio in links_for_section)
    selected = sorted(
        (row for row in studios if course_id == 'german' or row['level'] == 'C1'),
        key=lambda row: LEVELS.index(row['level']),
    )
    levels = tuple(level for level in LEVELS if any(row['level'] == level for row in selected))
    if (linked != Counter(row['id'] for row in selected)
            or Counter(row['level'] for row in selected) != {level: 2 for level in (LEVELS if course_id == 'german' else ('C1',))}):
        raise ValueError('The listening studios do not each have one matching Study lesson')

    manifest = read_json(AUDIO / 'recordings.json')
    receipts = manifest['recordings']
    if receipts.keys() != {row['id'] for row in studios}:
        raise ValueError('The recording manifest and catalog IDs differ')
    members = {}
    for studio in selected:
        identifier = studio['id']
        recording = (AUDIO / f'{identifier}.mp3').read_bytes()
        receipt = receipts[identifier]
        if (hashlib.sha256(recording).hexdigest() != receipt['sha256']
                or script_hash(studio['transcript']) != receipt['transcript_sha256']):
            raise ValueError(f'Recording or script hash mismatch for {identifier}')
        members[f'listening/audio/{identifier}.mp3'] = recording

    manifest['recordings'] = {row['id']: receipts[row['id']] for row in selected}
    members['listening/recordings.json'] = (json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    members['listening/index.html'] = render_page(selected, levels, manifest).encode('utf-8')
    return members


def render_page(studios: list[dict], levels: tuple[str, ...], manifest: dict) -> str:
    title = f'German Listening Practice · {levels[0]}'
    if len(levels) > 1:
        title += f'–{levels[-1]}'
    navigation = '\n'.join(f'<a href="#{level}">{level}</a>' for level in levels)
    exercises = json.dumps(studios, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    runtime = (APP / 'listening-studio.mjs').read_text(encoding='utf-8')
    exported = 'export function mountListeningStudios('
    if runtime.count(exported) != 1 or '</script' in runtime.lower():
        raise ValueError('The listening runtime cannot be safely embedded for offline use')
    runtime = runtime.replace(exported, 'function mountListeningStudios(', 1)
    voice = escape(manifest['voice'])
    model_card = escape(manifest['model_card'], quote=True)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{STYLES}</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <p>{INTRO}</p>
  <nav aria-label="Levels">{navigation}</nav>
</header>
<main id="exercises">
  <noscript>Enable local JavaScript to open the questions and transcript.</noscript>
</main>
<footer>
  <p>Recordings use synthetic German narration generated with {voice}. <a href="{model_card}">Voice model and licensing</a> · <a href="recordings.json">Recording provenance</a></p>
</footer>
<script type="application/json" id="studio-data">{exercises}</script>
<script>
(() => {{
{runtime}
  mountListeningStudios(document.getElementById('exercises'),
    JSON.parse(document.getElementById('studio-data').textContent), {{
      source: id => `audio/${{id}}.mp3`, groupByLevel: true,
    }});
  document.getElementById(location.hash.slice(1))?.scrollIntoView();
}})();
</script>
</body>
</html>
'''


def build_zip(output: Path, course_id: str = 'german') -> None:
    members = listening_members(course_id)
    members['README.txt'] = (
        'German Listening Practice\n\n'
        'Extract the ZIP first, then open listening/index.html in a browser.\n'
        'Keep the audio folder beside the HTML file. Internet access is optional.\n'
        'The exercises use synthetic German narration, record no grades, and send no answers.\n'
    ).encode('utf-8')
    with ZipFile(output, 'w', compression=ZIP_DEFLATED) as archive:
        for name, data in sorted(members.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--course', choices=COURSES, default='german')
    args = parser.parse_args()
    build_zip(args.output, args.course)


if __name__ == '__main__':
    main()
