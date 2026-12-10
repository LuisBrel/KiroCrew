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
    # Career and skill roadmap courses (level-0 starts).
    'git-github-from-zero': {
        'title': 'A commit is a saved snapshot',
        'idea': 'Git saves your work as snapshots called commits. Each commit has a message that says what changed.',
        'example': 'You write notes.txt and save a commit with the message “Add notes”. You can come back to that snapshot later.',
        'check': 'You fix a typo in notes.txt. What short message could you give the new commit?',
    },
    'linux-from-zero': {
        'title': 'Ask where you are',
        'idea': 'The shell always works inside one folder. The command pwd prints which folder that is.',
        'example': 'Typing pwd might print /home/mia. That is the folder the next command will use.',
        'code': 'pwd',
        'output': '/home/mia',
        'check': 'If pwd prints /home/leo, which folder will the shell look in first?',
    },
    'docker-from-zero': {
        'title': 'An image is a recipe, a container is a meal',
        'idea': 'A Docker image holds an app and what it needs. A container is one running copy made from an image.',
        'example': 'From one image called web you can start two containers. Each is a separate running copy.',
        'check': 'If you start three containers from the image web, how many images do you have?',
    },
    'aws-cloud-foundations': {
        'title': 'A Region is a place with data centers',
        'idea': 'AWS runs its services in Regions. A Region is a geographic area that holds several data centers.',
        'example': 'You create a storage bucket in the Region eu-west-1. The bucket lives in that Region.',
        'check': 'You create a bucket in eu-west-1. In which Region does its data live?',
    },
    'ai-engineer-from-zero': {
        'title': 'A prompt is the input to a model',
        'idea': 'A language model reads text you send, called a prompt, and writes text back.',
        'example': 'Prompt: “Name one fruit.” A model might reply “Apple.” The reply depends on the prompt.',
        'check': 'If you change the prompt to “Name one color,” what kind of word do you expect back?',
    },
    'data-analyst-from-zero': {
        'title': 'Rows are things, columns are facts',
        'idea': 'In a table, each row is one thing and each column is one fact about it.',
        'example': 'A sales table has a row per order. The columns are date, product and price.',
        'check': 'In that table, which column would you read to see what an order cost?',
    },
    'machine-learning-from-zero': {
        'title': 'Learning from labeled examples',
        'idea': 'A model learns by seeing examples with the right answer attached. Then it guesses for new examples.',
        'example': 'Show a model emails marked “spam” or “not spam”. Later it guesses the mark for a new email.',
        'check': 'In that example, what is the label on each training email?',
    },
    'ai-data-scientist-from-zero': {
        'title': 'Start with a question',
        'idea': 'A data project starts with a question the data can answer, before any code or model.',
        'example': '“Do customers who get a reminder come back more often?” can be answered with order data.',
        'check': 'What data would you need to answer whether reminders bring customers back?',
    },
    'full-stack-from-zero': {
        'title': 'The browser asks, the server answers',
        'idea': 'A web page comes from a request. The browser asks a server, and the server sends back the page.',
        'example': 'You type a web address. The browser sends a request, and the server replies with the page.',
        'check': 'In that example, which side sends the request?',
    },
    'rust-from-zero': {
        'title': 'Values are fixed unless you say so',
        'idea': 'In Rust a variable cannot change after you set it, unless you mark it with mut.',
        'example': 'let x = 5 keeps x at 5. let mut y = 5 lets you change y later.',
        'code': 'let mut y = 5;\ny = 6;\nprintln!("{}", y);',
        'output': '6',
        'check': 'If you write let x = 5 without mut, can you change x to 6 later?',
    },
    'ios-swift-from-zero': {
        'title': 'A constant holds a value',
        'idea': 'In Swift, let gives a name to a value that stays the same.',
        'example': 'let city = "Lisbon" stores the text Lisbon under the name city.',
        'code': 'let city = "Lisbon"\nprint(city)',
        'output': 'Lisbon',
        'check': 'If you change "Lisbon" to "Porto" on the first line, what will print?',
    },
    'ux-design-from-zero': {
        'title': 'Design for what people do',
        'idea': 'Good design starts by watching what people try to do, not by guessing what they want.',
        'example': 'You watch three people try to book a table. All three miss the button at the bottom.',
        'check': 'What would that tell you about where the booking button should go?',
    },
    'system-design-from-zero': {
        'title': 'One server has a limit',
        'idea': 'A single server can only handle so many requests at once. Past that, users wait.',
        'example': 'One server handles 100 requests a second. At 150 requests a second, 50 must wait.',
        'check': 'If a second identical server shares the load, how many requests a second can both handle together?',
    },
    'oncall-incident-response': {
        'title': 'An SLO is a target for service',
        'idea': 'A service level objective (SLO) is a target for how well a service should work, such as how often it answers.',
        'example': 'An SLO says 99 of every 100 requests must succeed. At 98 of 100, the target is missed.',
        'check': 'If 995 of 1000 requests succeed, is the 99% target met?',
    },
    'aws-cdk-cloudformation': {
        'title': 'Describe it, then create it',
        'idea': 'Infrastructure as code means you write down the resources you want, and a tool creates them.',
        'example': 'A template lists one storage bucket. CloudFormation reads it and creates that bucket.',
        'check': 'If you add a second bucket to the template, how many buckets will it describe?',
    },
    'typescript-from-zero': {
        'title': 'A type says what a value is',
        'idea': 'TypeScript lets you state what kind of value a name holds, such as a string or a number.',
        'example': 'let age: number = 30 says age holds a number, so putting text there is an error.',
        'code': 'let age: number = 30;\nconsole.log(age);',
        'output': '30',
        'check': 'Which type would you give to a name that holds the text "Mia"?',
    },
    'algorithms-timed-drills': {
        'title': 'Count the steps',
        'idea': 'To compare algorithms, count how many steps they take as the input gets longer.',
        'example': 'Checking each of 5 items once takes 5 steps. Checking 10 items once takes 10 steps.',
        'check': 'How many steps does one pass over 8 items take?',
    },
    'behavioral-interviews-star': {
        'title': 'STAR gives a story four parts',
        'idea': 'STAR stands for Situation, Task, Action and Result. It keeps an interview answer short and clear.',
        'example': 'Situation: a late project. Task: ship by Friday. Action: I cut one feature. Result: we shipped on time.',
        'check': 'In that example, which part is “we shipped on time”?',
    },
    'product-management-craft': {
        'title': 'Start with the problem',
        'idea': 'Product work starts with a problem users have, then looks at solutions.',
        'example': 'Users abandon checkout because it is slow. The problem is slow checkout, not a missing button.',
        'check': 'In that example, what is the user problem?',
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
    'git-github-from-zero': r'git(?: and github)?|github|version control',
    'linux-from-zero': r'linux|the shell|the command line',
    'docker-from-zero': r'docker|containers?',
    'aws-cloud-foundations': r'aws(?: cloud)?|amazon web services',
    'ai-engineer-from-zero': r'ai engineering|llm apps?|ai engineer',
    'data-analyst-from-zero': r'data analysis|data analytics|data analyst',
    'machine-learning-from-zero': r'machine learning|ml',
    'ai-data-scientist-from-zero': r'data science|ai and data science|data scientist',
    'full-stack-from-zero': r'full[- ]stack(?: web)?(?: development)?|web development',
    'rust-from-zero': r'rust',
    'ios-swift-from-zero': r'swift|ios(?: development)?',
    'ux-design-from-zero': r'ux(?: design)?|user experience',
    'system-design-from-zero': r'system design|distributed systems',
    'oncall-incident-response': r'on-?call|incident response|sre',
    'aws-cdk-cloudformation': r'cloudformation|aws cdk|cdk|infrastructure as code',
    'typescript-from-zero': r'typescript',
    'algorithms-timed-drills': r'algorithms?|data structures and algorithms|dsa',
    'behavioral-interviews-star': r'behaviou?ral interviews?|star interviews?|interviewing',
    'product-management-craft': r'product management|product manager',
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
