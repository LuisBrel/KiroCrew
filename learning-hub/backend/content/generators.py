"""What a generated artifact should *look* like, chosen before it is made.

Sibling of ``styles.py`` and the same idea: one read-only table per choice, published by
``api.settings()`` so the interface can only offer what this module knows, and remembered in the
``create`` section of the settings rather than in a browser. Nothing here is a second source of truth
-- a preset is a shortcut that *writes* the thing it stands for, and an empty choice means the
behaviour that existed before this module did.

Three tables, because three kinds of artifact are made differently:

* ``IMAGE_STYLES`` -- the look of a picture. Each entry carries the prompt fragment it adds, the
  negative prompt it implies and the square size it wants; a picture with no style chosen is built
  from exactly the words and the size the app used before.
* ``DECK_SIZES`` -- how many flashcards or quiz questions, which the app asks for as a sentence.
* ``DIAGRAM_KINDS`` -- which shape of diagram the tutor is asked to draw.
"""
from __future__ import annotations

#: The base wording every picture gets, style or not. Kept here (not inline at the call site) so the
#: "nothing chosen" case and the styled case are visibly built from the same sentence.
#: No style asks the model to draw words. A diffusion model renders letters as confident gibberish,
#: which is worse than no label at all -- it looks like information and is not. The pictures are
#: therefore drawn to be *looked at*, and every word a learner reads is real text the app renders
#: itself (the caption, the alt text, the transcript).
BASE_PROMPT = ("An educational explainer illustration of {topic}.{focus} Clean flat style, clear "
               "shapes, high contrast, plain white background, simple and uncluttered. No text, "
               "letters, numbers, labels or mathematical notation anywhere in the picture.")
BASE_NEGATIVE = ("text, letters, words, numbers, captions, labels, subtitles, writing, handwriting, "
                 "signature, watermark, formula, equation, mathematical notation, symbols, gibberish "
                 "text, blurry, cluttered, long paragraphs of text")

#: What a picture can look like. ``size`` must be one of ``config.IMAGE_SIZES``.
IMAGE_STYLES = {
    "clean-diagram": {
        "label": "Clean diagram",
        "blurb": "Flat shapes with arrows and a few short labels",
        "prompt": ("Draw it as a clean flat educational diagram: a few simple shapes joined by arrows, "
                   "thin dark outlines, high contrast on a plain white background, no words at all -- "
                   "position and colour carry the meaning."),
        "negative": "text, letters, numbers, labels, watermark",
        "size": 1024,
    },
    "photo-analogy": {
        "label": "Everyday photo",
        "blurb": "A real scene standing in for the idea",
        "prompt": ("Show it as one clear everyday photograph: a single subject, uncluttered "
                   "background, soft natural light, no text or writing anywhere."),
        "negative": "text, letters, words, numbers, labels, charts, collage, multiple panels, watermark",
        "size": 1024,
    },
    "labeled-figure": {
        # Was "Labelled figure", and asked for one or two words per part. The words came back as
        # confident nonsense, so the parts are now told apart by position and colour and the app
        # names them in the caption it writes itself.
        "label": "Pointed figure",
        "blurb": "One object, pointer lines to its parts",
        "prompt": ("Draw a textbook figure on a plain white background: one central object, a few "
                   "straight thin pointer lines to clearly separated parts, the parts told apart by "
                   "position and colour, plenty of white space. Every pointer line ends in a small "
                   "plain filled dot: no letters, no words, no numbers, no glyphs or symbols "
                   "anywhere, either on the lines or beside them."),
        "negative": ("handwriting, text, letters, numbers, labels, captions, glyphs, symbols, "
                     "lettering, annotation, watermark"),
        "size": 1328,
    },
    "side-by-side": {
        "label": "Side by side",
        "blurb": "Two panels compared, same style and scale",
        "prompt": ("Draw a two-panel comparison, left and right, the same style and scale in both, one "
                   "difference told with shape and colour, no arrows crossing between the panels, no "
                   "words anywhere."),
        "negative": "more than two panels, text, letters, numbers, labels, watermark",
        "size": 1328,
    },
    "step-strip": {
        "label": "Steps in a row",
        "blurb": "Three or four ordered frames of one process",
        "prompt": ("Draw three or four equally sized frames in a row, each one step of the same "
                   "process, left to right, the same style and scale in every frame, the order shown "
                   "by an arrow between them, no words or numbers anywhere."),
        "negative": "more than four frames, text, letters, numbers, labels, dense text, watermark",
        "size": 1328,
    },
}

#: How many items a deck holds, per kind. The numbers stay well inside ``practice.MAX_ITEMS``.
DECK_SIZES = {
    "quick": {"label": "Quick drill", "blurb": "A short burst, good before a session",
              "flashcards": 10, "quiz": 5},
    "standard": {"label": "Standard set", "blurb": "A full pass over the section",
                 "flashcards": 20, "quiz": 10},
    "deep": {"label": "Deep set", "blurb": "For a topic that keeps slipping",
             "flashcards": 40, "quiz": 20},
}

#: The diagram shapes the tutor is asked to draw (the same list its brief already named).
DIAGRAM_KINDS = {
    "flow": {"label": "Flow", "blurb": "A process, one step to the next"},
    "sequence": {"label": "Sequence", "blurb": "The order things happen in"},
    "concept_map": {"label": "Concept map", "blurb": "How the ideas connect"},
    "mind_map": {"label": "Mind map", "blurb": "One idea with its branches"},
    "contrast": {"label": "Contrast", "blurb": "Two things against each other"},
    "timeline": {"label": "Timeline", "blurb": "When things happen"},
}
#: How many nodes a diagram may carry (the diagram validator's own range).
DIAGRAM_NODES = (1, 24)


def image_view():
    """The table the GUI renders for a picture: what each look is, and what it does."""
    return {key: {"label": row["label"], "blurb": row["blurb"], "prompt": row["prompt"],
                  "negative": row["negative"], "size": row["size"]}
            for key, row in IMAGE_STYLES.items()}


def deck_view():
    return {key: {"label": row["label"], "blurb": row["blurb"],
                  "counts": {"flashcards": row["flashcards"], "quiz": row["quiz"]}}
            for key, row in DECK_SIZES.items()}


def diagram_view():
    return {key: {"label": row["label"], "blurb": row["blurb"]} for key, row in DIAGRAM_KINDS.items()}


def defaults_view():
    """Nothing chosen: every key empty, which is what keeps the old behaviour byte-identical."""
    return {"image_style": "", "deck_size": "", "diagram_kind": "",
            "sizes": list(IMAGE_STYLES), "decks": list(DECK_SIZES), "shapes": list(DIAGRAM_KINDS)}


def image_style_line(key):
    """What a chosen look adds to a brief (empty when none was chosen)."""
    row = IMAGE_STYLES.get(key)
    return f" {row['prompt']}" if row else ""


def deck_request(kind, key, topic, focus=""):
    """The sentence the tutor is asked for a deck of *kind* with, or the plain one when none is chosen."""
    row = DECK_SIZES.get(key)
    count = row.get(kind) if row else None
    noun = {"flashcards": "flashcards", "quiz": "questions with model answers"}.get(kind, kind)
    if not count:
        count = 10 if kind == "flashcards" else 5
    extra = " and four choices each" if kind == "quiz" else ""
    return f"Please write {count} {noun}{extra} on \"{topic}\"{focus} from my course sources"
