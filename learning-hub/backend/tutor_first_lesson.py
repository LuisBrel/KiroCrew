"""App-authored first lessons for explicit, open course starts."""

import json
import re


_LESSONS = {
    'math-analysis': {
        'title': 'Put two groups together',
        'idea': 'Adding means finding how many things you have when you put groups together.',
        'example': 'Count both groups. There are five buttons altogether.',
        'check': 'Put three buttons next to four more. How many are there altogether?',
        'groups': [3, 2],
    },
    'computer-vision': {
        'title': 'A picture is a grid',
        'idea': 'A digital picture is a grid of tiny spots called pixels. Each pixel has a color.',
        'example': 'A grid with two rows and three columns has six pixels.',
        'check': 'How many pixels are in a grid with two rows and four columns?',
    },
    'statistics': {
        'title': 'Count matching answers',
        'idea': 'A count tells you how many times the same answer occurs.',
        'example': 'Three people chose red, blue, red. Red was chosen twice.',
        'check': 'Four people chose tea, water, tea, tea. How many chose tea?',
    },
    'artificial-intelligence': {
        'title': 'Label an example',
        'idea': 'A label gives a learning system the intended answer for an example.',
        'example': 'When teaching a system to recognize fruit, you can label a photo of an apple “apple”.',
        'check': 'What label would you attach to a photo of a pear?',
    },
    'german': {
        'title': 'Say hello',
        'idea': '“Hallo” is a common German greeting. It means “hello”.',
        'example': 'You see a friend and say “Hallo!”',
        'check': 'A friend waves. What short German greeting can you say back?',
    },
    'python': {
        'title': 'Give a value a name',
        'idea': 'A name lets Python find a value again.',
        'example': 'Give the text “Mia” the name name, then print the value stored under that name.',
        'code': 'name = "Mia"\nprint(name)',
        'output': 'Mia',
        'check': 'If you change “Mia” to “Leo” on the first line, what will the second line print?',
    },
    'cloud-computing': {
        'title': 'A copy on another computer',
        'idea': 'Some apps keep a copy on another computer. Your phone gets it by connecting to that computer.',
        'example': 'Save a photo online from your phone. On your connected laptop, open the same photo account to see it.',
        'check': 'If your phone is off but the laptop is connected, which device can show the online photo?',
    },
    'oop-functional-python': {
        'title': 'An object holds its own information',
        'idea': 'An object can hold information about one thing.',
        'example': 'A mug object for a blue mug stores blue. A separate mug object for a green mug stores green.',
        'check': 'Which color would a new mug object store if it represents a yellow mug?',
    },
    'sql-databases': {
        'title': 'Read one column',
        'idea': 'SELECT can return a single column from a table.',
        'example': 'If the Books table contains Pines and Map, SELECT title FROM Books returns those two titles.',
        'check': 'If Books also has an author column, what kind of information would SELECT author FROM Books return?',
    },
    'german-c1': {
        'title': 'Give a reason for a different view',
        'idea': 'You can explain a disagreement by saying why you see it differently.',
        'example': '“Ich sehe das anders, weil der Plan zu teuer ist.” The reason is that the plan costs too much.',
        'check': 'How would you keep the opening and give “the deadline is too short” as your reason in German?',
    },
    'spanish': {
        'title': 'Say hello',
        'idea': '“Hola” is a common Spanish greeting. The h is silent.',
        'example': 'You meet a neighbor and say “¡Hola!”',
        'check': 'Someone waves to you. What short Spanish greeting can you say back?',
    },
    'research-methods': {
        'title': 'Turn a broad topic into a testable question',
        'idea': 'A research question names what you compare and what outcome you measure.',
        'example': 'Instead of “Is sleep good?”, ask “Do students who sleep 8 hours score higher on a memory quiz than those who sleep 5?”',
        'check': 'What outcome would you measure to test whether flashcards improve vocabulary recall?',
    },
    'interdisciplinary-knowledge': {
        'title': 'One problem, different questions',
        'idea': 'Different subjects can answer different parts of the same problem.',
        'example': 'To cool a schoolyard, science asks how much shade changes the temperature. Budgeting asks what new trees cost.',
        'check': 'Which of those fields would help estimate the cost of a shade canopy?',
    },
    'communication-business': {
        'title': 'Lead with the news',
        'idea': 'Begin a work update with what changed so the reader can find it quickly.',
        'example': '“The shipment will arrive Friday, one day late.”',
        'check': 'A meeting moves from 10 to 11. What would your first sentence say?',
    },
}

_SUBJECTS = {
    'math-analysis': r'maths?|mathematics(?: analysis)?|math analysis|analysis',
    'computer-vision': r'computer vision',
    'statistics': r'statistics|stats',
    'artificial-intelligence': r'artificial intelligence|ai',
    'german': r'german',
    'python': r'python|programming',
    'cloud-computing': r'cloud computing|the cloud',
    'oop-functional-python': r'object[- ]oriented (?:python|programming)|oop(?: and functional python)?|functional python',
    'sql-databases': r'sql(?: and (?:relational )?databases)?|(?:relational )?databases',
    'german-c1': r'c1 german|german c1|advanced german|german',
    'spanish': r'spanish',
    'research-methods': r'research methods?|scientific methods?|research design',
    'interdisciplinary-knowledge': r'(?:broad )?interdisciplinary knowledge|interdisciplinary studies',
    'communication-business': r'communication (?:and|&) business(?: practice)?|business communication',
}
_DEPTH = r'(?:from (?:scratch|zero)|(?:from|at) the (?:very )?beginning|with the basics)'
_GENERIC = r'this(?: course| subject)?|the (?:course|subject)'
_SPLIT = re.compile(r'[.!?]+\s*|,\s*(?:but\s+)?')
_LEVEL = re.compile(rf'\b{_DEPTH}\b|\b(?:basics|foundations)\b')
_BEGIN = re.compile(rf"(?:i(?:'m| am) )?(?:(?:a |an )?(?:(?:complete|absolute|total) )?beginner|(?:just )?starting {_DEPTH})")
_BACKGROUND = {
    'python': re.compile(r"i(?:'ve| have) never (?:programmed(?: (?:in anything|before))?|written (?:a program|code))"),
    'cloud-computing': re.compile(r"i use a (?:phone|laptop|computer)(?: and (?:a )?(?:phone|laptop|computer))?|"
                                  r"i(?:'ve| have) never dealt with servers"),
}
KEY = 'learningHubFirstLesson'
CONTINUATION_KEY = 'learningHubFirstLessonContinuation'
_NEW_SCOPE = re.compile(
    r'\b(?:switch (?:to|topics?)|change (?:the )?topics?|new (?:topic|section)|move on to|go to (?:unit|section)|'
    r'(?:from|using|in) (?:unit|section|chapter)|(?:unit|section|chapter) [a-z]?[0-9]|'
    r'(?:teach|show|explain) .{1,40} instead|study plan|roadmap|syllabus)\b', re.I,
)


def _broad_request(course, message):
    if len(message) > 420:
        return False
    subject = rf'(?:{_SUBJECTS[course]}|{_GENERIC})'
    learn = re.compile(rf"i(?:(?: want| would like)|'d like) to "
                       rf'(?:start )?learn (?:to speak |the (?:basics|foundations) of )?{subject}(?: {_DEPTH})?')
    start = re.compile(rf"(?:please )?(?:(?:can|could|would) (?:you|we) |let's )?"
                       rf'(?:(?:start|begin)(?: (?:teaching me|learning)(?: {subject})?)?|teach me(?: (?:the basics of )?{subject})?)'
                       rf'(?: {_DEPTH}| from there)?(?: please)?')
    level = re.compile(rf"(?:i(?:'m| am) (?:completely |totally )?new to {subject}|"
                       rf"i (?:don't|do not) know any {subject}(?: yet)?|"
                       rf"i(?:'ve| have) never (?:learned|learnt|studied|used) {subject}(?: before)?)")
    clauses = _SPLIT.split(message.strip().lower().replace('’', "'"))
    asks_to_start = beginner = False
    background = _BACKGROUND.get(course)
    for clause in clauses:
        clause = ' '.join(clause.split())
        if not clause or clause == 'please':
            continue
        if learn.fullmatch(clause) or start.fullmatch(clause):
            asks_to_start = True
            beginner |= bool(_LEVEL.search(clause))
        elif level.fullmatch(clause) or _BEGIN.fullmatch(clause):
            beginner = True
        elif background and background.fullmatch(clause):
            beginner |= 'never' in clause
        else:
            return False
    return asks_to_start and beginner


def study_scope(selected):
    location = selected.get('guide_location')
    location = location if isinstance(location, dict) else {}
    return [selected.get('topic_id'), location.get('unit'), location.get('section')]


def select(course, message, mode, rows, selected):
    if (course not in _LESSONS or mode not in ('default', 'auto')
            or any(row.get('role') == 'user' for row in rows if isinstance(row, dict))
            or not _broad_request(course, message)):
        return None
    return {'course': course, 'request': message, 'scope': study_scope(selected), **_LESSONS[course]}


def companion_guidance(card, *, followup=False):
    visible = {key: value for key, value in card.items() if key not in ('course', 'request', 'scope')}
    lesson = json.dumps(visible, ensure_ascii=False)
    if followup:
        return ('\nThe app began this conversation with the first lesson below. '
                'Treat this as the lesson the learner saw. Answer their current request. '
                'If they answer the check, give brief feedback without repeating the full lesson. '
                'If they ask about their own example, make the smallest correction using their numbers or wording. '
                'Keep the earlier learner instructions and omit unrelated examples and guide commentary.\n'
                f'<shown_first_lesson>\n{lesson}\n</shown_first_lesson>\n')
    return ('\nThe app shows the complete first lesson below. The visible card includes the only worked example and '
            'one unanswered check. Do not solve the check, add material, offer an activity, or call tools. '
            'Reply only with Ready.\n'
            f'<shown_first_lesson>\n{lesson}\n</shown_first_lesson>\n')


def previous_card(course, message, rows, selected):
    """Recover a starter from the preceding learner turn or one signed continuation."""
    if _NEW_SCOPE.search(message):
        return None
    continuation = False
    for row in reversed(rows):
        if not isinstance(row, dict) or row.get('role') != 'user':
            continue
        meta = row.get('meta')
        if not isinstance(meta, dict):
            return None
        if meta.get(CONTINUATION_KEY) is True and not continuation:
            continuation = True
            continue
        stored = meta.get(KEY)
        text = row.get('content')
        if not isinstance(text, str) or not isinstance(stored, dict):
            return None
        return stored if stored == select(course, text, 'default', (), selected) else None
    return None
