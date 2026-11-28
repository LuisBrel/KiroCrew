"""Conservative story candidate matching; all text is untrusted data."""
import hashlib
import re
import unicodedata

STOP = frozenset('a an and are as at be by for from has have how in into is it its new of on or post release released says the their this to update with'.split())
GENERIC = frozenset('nvidia openai google anthropic microsoft meta apple amazon hugging face ai model models weights company companies research paper news announcement announced launch launches launching released release github repository tool tools agent agents local locally update updates inference gpu cpus memory benchmark benchmarks evaluation evaluations performance language silicon available supports supporting improve improved improves announces announced announcement system systems technology release released feature features new training dataset datasets results result framework frameworks'.split())
VERSION = re.compile(r'(?<![\w.])v?\d+(?:\.\d+)+(?![\w.])', re.I)
WORD = re.compile(r'[^\W_]+', re.UNICODE)
NUMBER = re.compile(r'(?<![\w.])\d+(?:\.\d+)*(?:%|[bBmMkK])?(?![\w.])')
NAMED_VERSION = re.compile(r'\b(gemini|claude|qwen|llama|gpt|deepseek|nemotron|flint|inkling)\s*[- ]?\s*(\d+(?:\.\d+)*)\b', re.I)


def tokens(text):
    text = unicodedata.normalize('NFKC', text or '').casefold()
    return {w for w in WORD.findall(text) if len(w) >= 3 and w not in STOP and not w.isdigit()}


def versions(text):
    return {v.lstrip('vV') for v in VERSION.findall(text or '')}


def has_new_numbers(previous, current):
    """New numeric details can be meaningful; never silently collapse them."""
    before = {x.casefold() for x in NUMBER.findall(previous or '')}
    after = {x.casefold() for x in NUMBER.findall(current or '')}
    return bool(after - before)


def named_versions(text):
    return {(name.casefold(), number) for name, number in NAMED_VERSION.findall(text or '')}


def previous_identical_observation(db, sid, subject, summary):
    """Find a prior matching summary; source text still needs model review."""
    def normalized(value):
        return ' '.join(unicodedata.normalize('NFKC', value or '').casefold().split())
    current = normalized(subject), normalized(summary)
    return next(((old_subject, old_summary) for old_subject, old_summary in db.execute(
                   'SELECT subject, summary FROM radar_story_observations WHERE story_id=?', (sid,))
                 if (normalized(old_subject), normalized(old_summary)) == current), None)


def candidates(db, subject, summary, limit=3):
    """Return a few plausible matches, never a decision to suppress."""
    title = tokens(subject)
    body = tokens(summary)
    current_versions = versions(subject)
    current_named_versions = named_versions(subject)
    found = []
    rows = db.execute('SELECT id, subject, summary, source_link FROM radar_stories ORDER BY last_seen DESC')
    for sid, old_subject, old_summary, link in rows:
        old_title = tokens(old_subject)
        common = title & old_title
        old_versions = versions(old_subject)
        old_named_versions = named_versions(old_subject)
        shared_names = {x[0] for x in current_named_versions} & {x[0] for x in old_named_versions}
        if any({n for name, n in current_named_versions if name == model}.isdisjoint(
                {n for name, n in old_named_versions if name == model}) for model in shared_names):
            continue
        if current_versions and old_versions and current_versions.isdisjoint(old_versions):
            continue
        title_score = len(common) / max(1, min(len(title), len(old_title)))
        body_old = tokens(old_summary)
        body_common = body & body_old
        body_score = len(body_common) / max(1, min(len(body), len(body_old)))
        # A paraphrased title can use different words. In that case require a
        # much stronger overlap of distinctive terms in the two summaries.
        title_match = len(common) >= 2 and bool(common - GENERIC) and title_score >= 0.45 and body_score >= 0.20
        body_match = len(body_common) >= 4 and len(body_common - GENERIC) >= 3 and body_score >= 0.55
        # A distinctive proper name can identify a common event even when the
        # two summaries cover different parts of it. This only proposes a
        # model comparison; it never suppresses a post on its own.
        current_names = {w.casefold() for w in WORD.findall(subject) if len(w) >= 10 and w[0].isupper()}
        old_names = {w.casefold() for w in WORD.findall(old_subject) if len(w) >= 10 and w[0].isupper()}
        name_match = bool((current_names & old_names) - GENERIC) and bool(body_common - GENERIC)
        # An exact model family and version is a useful candidate even when an
        # implementation update uses very different wording. The local model
        # still decides whether it is the same story, an update, or different.
        named_version_match = bool(current_named_versions & old_named_versions)
        if not (title_match or body_match or name_match or named_version_match):
            continue
        found.append((title_score + body_score + int(named_version_match), sid, old_subject, old_summary, link))
    found.sort(key=lambda x: (-x[0], x[1]))
    return found[:limit]


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS radar_stories (id TEXT PRIMARY KEY, subject TEXT NOT NULL, summary TEXT NOT NULL, category TEXT NOT NULL, source_link TEXT, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS radar_story_sources (text_hash TEXT PRIMARY KEY, story_id TEXT NOT NULL, source_link TEXT, observed TEXT NOT NULL, FOREIGN KEY(story_id) REFERENCES radar_stories(id))')
    db.execute('CREATE TABLE IF NOT EXISTS radar_story_observations (text_hash TEXT PRIMARY KEY, story_id TEXT NOT NULL, subject TEXT NOT NULL, summary TEXT NOT NULL, source_link TEXT, relation TEXT NOT NULL, observed TEXT NOT NULL, FOREIGN KEY(story_id) REFERENCES radar_stories(id))')


def new_story(db, subject, summary, category, link, stamp, text_hash):
    sid = hashlib.sha256((text_hash + '\\n' + subject).encode('utf-8')).hexdigest()
    db.execute('INSERT OR IGNORE INTO radar_stories(id,subject,summary,category,source_link,first_seen,last_seen) VALUES (?,?,?,?,?,?,?)', (sid, subject, summary, category, link, stamp, stamp))
    add_source(db, sid, text_hash, link, stamp)
    observe(db, sid, text_hash, subject, summary, link, 'new', stamp)
    return sid


def add_source(db, sid, text_hash, link, stamp):
    db.execute('INSERT OR IGNORE INTO radar_story_sources(text_hash,story_id,source_link,observed) VALUES (?,?,?,?)', (text_hash, sid, link, stamp))
    db.execute('UPDATE radar_stories SET last_seen=? WHERE id=?', (stamp, sid))


def observe(db, sid, text_hash, subject, summary, link, relation, stamp):
    # Retain the bounded summary of every source so a mistaken grouping can be audited.
    if relation not in ('new', 'same', 'update'):
        raise ValueError('invalid story relation')
    db.execute('INSERT OR IGNORE INTO radar_story_observations(text_hash,story_id,subject,summary,source_link,relation,observed) VALUES (?,?,?,?,?,?,?)',
               (text_hash, sid, subject, summary, link, relation, stamp))
