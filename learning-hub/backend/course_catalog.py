"""Approved course identities, display titles and stable session folder labels."""
COURSE_TITLES = {
    "math-analysis": "Mathematics: Analysis",
    "computer-vision": "Computer Vision",
    "statistics": "Statistics",
    "artificial-intelligence": "Artificial Intelligence",
    "german": "German A1 to C1",
    "python": "Python",
    "cloud-computing": "Cloud Computing",
    "oop-functional-python": "Object Oriented and Functional Programming with Python",
    "sql-databases": "(SQL · Postgres) SQL and Relational Databases",
    "german-c1": "German B2 to C1",
    "spanish": "Spanish A1 to B2",
    "research-methods": "Research Methods",
    "interdisciplinary-knowledge": "Broad Interdisciplinary Knowledge",
    "communication-business": "Communication & Business Practice",
}
COURSES = tuple(COURSE_TITLES)
FAMILY_IDS = ("interdisciplinary-knowledge", "communication-business")

# Keep a previously installed folder label here when its course title changes.
SESSION_FOLDER_LABELS = {
    "german": "German",
    "python": "Python",
    "sql-databases": "SQL and Relational Databases",
}

# Formats of the IU modules linked to these courses. The app's course tools use
# this catalog without requiring a learner's private degree progress file.
ASSESSMENT_FORMATS = {
    "math-analysis": ("timed-exam",),
    "computer-vision": ("timed-exam", "project-report"),
    "statistics": ("timed-exam",),
    "artificial-intelligence": ("timed-exam",),
    "python": ("timed-exam",),
    "cloud-computing": ("timed-exam", "portfolio"),
    "oop-functional-python": ("portfolio",),
    "interdisciplinary-knowledge": ("case-study",),
    "communication-business": ("oral-assignment",),
}
