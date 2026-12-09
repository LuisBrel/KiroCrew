"""Verified links from Study units to the university PDFs ingested by Exam Prep."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import practice
from content_routes import FileReply
from service import course_outline


@dataclass(frozen=True)
class Deck:
    id: str
    source: str
    sha256: str
    # (Study unit ID, exact Study unit title, first relevant PDF page, display title)
    links: tuple[tuple[str, str, int, str], ...]
    alternate_source: str = ""


# Source files and digests come from the Syntea sync manifests. The deck unit
# headings and study goals were checked against the imported coursebook-to-guide
# crosswalk. A university session number is not a Learning Hub unit number.
_DECKS = {
    "cloud-computing": (
        Deck("session-1", "Session_01_DLBDSCC01_01_Introduction_to_cloud_computing.pdf",
             "1ea8defadb3ea4dc4a29b7630778013d3fc41f0db8d7096cb215090d6e78e7e4",
             (("u1", "Introduction to Cloud Computing", 4, "Introduction to cloud computing"),)),
        Deck("session-2", "Session_02_DLBDSCC01_02_Enabling_technologies.pdf",
             "6237e47248486412f6283b56810027b56ea6b4a9ffa1ca9fdb048c82dd7663d2",
             (("u2", "Enabling Technologies", 3, "Enabling technologies"),)),
        Deck("session-3", "Session_03_DLBDSCC01_03_Serverless_computing.pdf",
             "b615e2b7938ecf609edabb9c0470fb01bd7819d5476e52d41437344fdf923df6",
             (("u3", "Serverless Computing", 3, "Serverless computing"),)),
        Deck("session-4", "Session_04_DLBDSCC01_04_Established_cloud_platforms.pdf",
             "51bd417d529e2c566e566a993feeea8e9218b8c4529b300c88a5e9383afb1cf1",
             (("u4", "Established Cloud Platforms", 3, "Established cloud platforms"),)),
        Deck("session-5", "Session_05_DLBDSCC01_05_Data_science_in_the_cloud.pdf",
             "79c6f38863053f9703d380d6ede7c4df3f58f7257a21887025030398c24eb506",
             (("u5", "Data Science in the Cloud", 3, "Data science in the cloud"),)),
        Deck("course-recap", "Session_06_DLBDSCC01_06_OverallWrapUp.pdf",
             "f81ce2da23333799d5e94900d38b3c06ca52f065dc8e39fa29ef4a5f054c000e",
             (("u1", "Introduction to Cloud Computing", 6, "Course recap — cloud delivery models"),
              ("u2", "Enabling Technologies", 8, "Course recap — Docker and containers"),
              ("u3", "Serverless Computing", 11, "Course recap — serverless functions"),
              ("u4", "Established Cloud Platforms", 14, "Course recap — platform comparison"),
              ("u5", "Data Science in the Cloud", 15, "Course recap — data science on AWS"))),
    ),
    # Two lecturer cohorts per unit: the 2023 session decks and the Q4-2024 slide decks.
    # Pages are the unit title slide (or the revision slide in session 6).
    "math-analysis": (
        Deck("session-1", "Session_01_DLBDSMFC01_Session_1_20230613.pdf",
             "678d398e740eba422382614feb9dc99f312e8d775d12cb346ac5031d4c0673c7",
             (("u1", "Sequences and Series", 4, "Sequences and series"),)),
        Deck("session-2", "Session_02_DLBDSMFC01_Session_2_20230613.pdf",
             "5c441085b15e0735dff54f98eaa3ee4f8b87493e57ff4d3a72e3196e854ba276",
             (("u2", "Functions and Inverse Functions", 3, "Functions and inverse functions"),)),
        Deck("session-3", "Session_03_DLBDSMFC01_Session_3_20230613.pdf",
             "82fd9e6f960c91d3b495e3270be7ae127709ec1148416a4667c9d36442aef328",
             (("u3", "Differential Calculus", 3, "Differential calculus"),)),
        Deck("session-4", "Session_04_DLBDSMFC01_Session_4_20230613.pdf",
             "86e047bf7b6d504d075f5df9f1e4655980147a89d53b4fb66aa601b07d26210e",
             (("u4", "Integral Calculus", 3, "Integral calculus"),)),
        Deck("session-5", "Session_05_DLBDSMFC01_Session_5_20230920.pdf",
             "02f1a1be8984f75ee137952b79a9fad44bf225832f60f761b4db684098c9bdda",
             (("u5", "Differential Equations", 3, "Differential equations"),)),
        Deck("course-recap", "Session_06_DLBDSMFC01_Session_6_20230613.pdf",
             "5010803762cd3291b84b4e7237683fcfca7b0e71929e5382073f5e8c72c01fe5",
             (("u1", "Sequences and Series", 6, "Course recap — sequences and series"),
              ("u2", "Functions and Inverse Functions", 7, "Course recap — functions"),
              ("u3", "Differential Calculus", 8, "Course recap — differential calculus"),
              ("u4", "Integral Calculus", 9, "Course recap — integral calculus"),
              ("u5", "Differential Equations", 10, "Course recap — differential equations"))),
        Deck("q4-2024-session-1", "Slides_DLBDSMFC01_Q4-2024_Session_1.pdf",
             "ce352dac48fa74dddce8e2d723881a4630d9027d27ba9519685281bb150bfc4b",
             (("u1", "Sequences and Series", 4, "Sequences and series (Q4-2024 slides)"),)),
        Deck("q4-2024-session-2", "Slides_DLBDSMFC01_Q4-2024_Session_2.pdf",
             "0267e895cce47a55900c124bf87724cab7dc785b3742f631a33bc107a8e7522e",
             (("u2", "Functions and Inverse Functions", 3, "Functions and inverse functions (Q4-2024 slides)"),)),
        Deck("q4-2024-session-3", "Slides_DLBDSMFC01_Q4-2024_Session_3.pdf",
             "2cff0aa355237a1d5bb883844cc9f49cd10235eb2810fb6ad340cecdcbf270af",
             (("u3", "Differential Calculus", 3, "Differential calculus (Q4-2024 slides)"),)),
        Deck("q4-2024-session-4", "Slides_DLBDSMFC01_Q4-2024_Session_4.pdf",
             "9d72781c0f49b7274e2ee31790e3082a39ae3886a6209142edfc117645957083",
             (("u4", "Integral Calculus", 3, "Integral calculus (Q4-2024 slides)"),)),
        Deck("q4-2024-session-5", "Slides_DLBDSMFC01_Q4-2024_Session_5.pdf",
             "5c29bf3d97108dd18b4f51eb34950762e4a945b41bd2ea48277898247268dca3",
             (("u5", "Differential Equations", 3, "Differential equations (Q4-2024 slides)"),)),
    ),
    "statistics": (
        Deck("session-1", "Session_01_DLBDSSPDS01-01.pdf",
             "d9874352a549220117c8039fb4482ccb3b38808f0a54128ee2b943aeda4139c8",
             (("u1", "Introduction to Probability Theory", 4, "Probability"),)),
        Deck("session-2", "Session_02_DLBDSSPDS01-01.pdf",
             "c62ddb132beb4e76119bdf5ba0b3f76ada60b8e11fdf5207307714ecba233598",
             (("u2", "Random Variables and Distributions", 3, "Random variables"),)),
        Deck("session-3", "Session_03_DLBDSSPDS01-01.pdf",
             "ae2dbc31ad04782190a883f9e0338027768acc92ce69979e8022dc0f1d7e8665",
             (("u3", "Multivariate Distributions", 3, "Joint distributions"),)),
        Deck("session-4", "Session_04_DLBDSSPDS01-01.pdf",
             "f4e043cf039629908eb48eeb6c7268beea1074fa7f5259883f11c6a8356e1f90",
             (("u4", "Expectation and Moments", 3, "Expectation and variance"),)),
        Deck("session-5", "Session_05_DLBDSSPDS01-01.pdf",
             "a4e5f44b6164dca0b61823ce72ebe11566875ab8ec72284c5eac841cdf1dc055",
             (("u4", "Expectation and Moments", 3, "Central moments and moment-generating functions"),)),
        Deck("session-6", "Session_06_DLBDSSPDS01-01.pdf",
             "1d9b606efc50da5c9fb8043e91f9f97a315040488f69ae8e02fde249da013f96",
             (("u5", "Limit Theorems and Inequalities", 3, "Inequalities and limit theorems"),)),
    ),
    "python": (
        Deck("session-1", "Session_01_DLBDSIPWP01_Session_1.pdf",
             "fc76556c98fdf2fb0b36c43f25c310312f11606d9435bb7d0a4be7181668739c",
             (("u2", "Tools, Execution, Git, and Reproducible Workspaces", 10, "Python installation and Jupyter"),),
             alternate_source="Session_01_DLBDSIPWP01.pdf"),
        Deck("session-2", "Session_02_DLBDSIPWP01_Session_2.pdf",
             "e846a619bf5e3cd5aab49f8dfcdd1ab85bb3e2a1ad32e9ab135825fa7c1d0897",
             (("u3", "Values, Types, Expressions, and Control Flow", 7, "Variables and data types"),
              ("u4", "Collections, Mutability, Iteration, and Complexity", 10, "Collections"),
              ("u6", "Files, Structured Data, Exceptions, Logging, and Debugging", 12, "File operations"))),
        Deck("session-3", "Session_03_DLBDSIPWP01_Session_3.pdf",
             "739a75b16e1caf7974552879f1936e6361afe8795e13ce72d6069de39018fa80",
             (("u3", "Values, Types, Expressions, and Control Flow", 7, "Expressions, conditionals, and loops"),
              ("u4", "Collections, Mutability, Iteration, and Complexity", 14, "Iterators and comprehensions"))),
        Deck("session-4", "Session_04_DLBDSIPWP01_Session_4.pdf",
             "4476f8c0ba05ebf0f22c2d2aea7e4162176b79898291fdf6e9c0a1790d2b17de",
             (("u5", "Functions, Scope, and Decomposition", 7, "Functions and scope"),)),
        Deck("session-5", "Session_05_DLBDSIPWP01_Session_5.pdf",
             "a344e659fda0f63a54e191497b01e23cce81d3dc3fcd86f0e0043e2dc9495a3f",
             (("u6", "Files, Structured Data, Exceptions, Logging, and Debugging", 7, "Errors, exceptions, and logging"),)),
        Deck("session-6", "Session_06_DLBDSIPWP01_Session_6.pdf",
             "c61bb8c657c1ef359e36651471ab5ebebca188c4ede63a71aca977639e9cdf1b",
             (("u7", "Modules, Packages, Command-Line Interfaces, and Git Workflow", 7, "Modules and namespaces"),
              ("u11", "Scientific Python: NumPy, Notebooks, and Visualization", 12, "NumPy and Matplotlib"),
              ("u12", "Data Systems: pandas, SQL, Quality, and Reproducibility", 18, "Introduction to pandas"),
              ("u15", "scikit-learn Pipelines, Models, Tuning, and Interpretation", 20, "Introduction to scikit-learn"))),
    ),
}

_MAX_DECK_BYTES = 16 * 1024 * 1024


def _unit_decks(course: str, unit: str):
    decks = _DECKS.get(course)
    if not decks:
        return
    candidates = [(deck, title, page, label) for deck in decks
                  for unit_id, title, page, label in deck.links if unit_id == unit]
    if not candidates:
        return
    current = next((item for item in course_outline(course)["units"] if item["id"] == unit), None)
    if current is not None:
        for deck, title, page, label in candidates:
            if current["title"] == title:
                yield deck, page, label


def _read_deck(course: str, deck: Deck) -> bytes | None:
    for name in filter(None, (deck.source, deck.alternate_source)):
        try:
            with practice.open_exam_prep_material(course, f"sessions/{name}") as file:
                if not 0 < file.size <= _MAX_DECK_BYTES:
                    continue
                data = file.handle.read(_MAX_DECK_BYTES + 1)
        except (KeyError, OSError, ValueError):
            continue
        if (len(data) == file.size and data.startswith(b"%PDF-")
                and hashlib.sha256(data).hexdigest() == deck.sha256):
            return data
    return None


def list_decks(course: str, unit: str) -> dict:
    decks = []
    unavailable = []
    for deck, page, title in _unit_decks(course, unit):
        if _read_deck(course, deck) is None:
            unavailable.append({"id": deck.id, "title": title})
        else:
            decks.append({"id": deck.id, "title": title, "page": page})
    return {"course_id": course, "unit_id": unit, "decks": decks, "unavailable": unavailable}


def open_deck(course: str, unit: str, deck_id: str) -> FileReply:
    for deck, _, _ in _unit_decks(course, unit):
        if deck.id == deck_id:
            data = _read_deck(course, deck)
            if data is not None:
                return FileReply("application/pdf", f"{course}-{deck.id}.pdf", data=data)
            break
    raise KeyError("University slides unavailable for this unit")
