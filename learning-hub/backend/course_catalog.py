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
    "git-github-from-zero": "(Git & GitHub) Git and GitHub from Zero",
    "linux-from-zero": "(Linux) Linux from Zero: Shell, Admin and Networking",
    "docker-from-zero": "(Docker) Docker and Containers: From Zero to Deployed",
    "aws-cloud-foundations": "(AWS Cloud) AWS Cloud Foundations: from zero to deployed",
    "ai-engineer-from-zero": "(AI Engineer) AI Engineer from Zero: LLM Apps, RAG, Agents and Evaluation",
    "data-analyst-from-zero": "(Data Analyst) Data Analyst: From Spreadsheet to Insight",
    "machine-learning-from-zero": "(Machine Learning) Machine Learning from Zero",
    "ai-data-scientist-from-zero": "(AI Data Scientist) AI and Data Science: From Zero to a Reproducible Project",
    "full-stack-from-zero": "(Full-Stack Web) Full-Stack Web Development: From Zero to a Deployed App",
    "rust-from-zero": "(Rust) Rust from Zero to Production",
    "ios-swift-from-zero": "(iOS · Swift) iOS Development with Swift, from Zero to App Store",
    "ux-design-from-zero": "(UX Design) UX Design: Behavior-Driven Design from Zero",
    "system-design-from-zero": "(System Design) System Design and Distributed Systems from Zero",
    "oncall-incident-response": "(On-Call · SRE) On-Call and Incident Response: SLOs, Alerts, Runbooks and Postmortems",
    "aws-cdk-cloudformation": "(AWS CDK · IaC) Infrastructure as Code on AWS: CloudFormation and CDK",
    "typescript-from-zero": "(TypeScript) TypeScript from Zero: Types for JavaScript, Node and React",
    "algorithms-timed-drills": "(Algorithms · DSA) Algorithms Under Time: Graphs, Dynamic Programming and Timed Drills",
    "behavioral-interviews-star": "(STAR) Behavioural Interviews and Career Moves: Leadership Principles, STAR and Applications",
    "product-management-craft": "(PM) Product Management Craft: Strategy, Roadmaps, Prioritisation, PRDs and Metrics",
    "interdisciplinary-knowledge": "Broad Interdisciplinary Knowledge",
    "communication-business": "Communication & Business Practice",
}
COURSES = tuple(COURSE_TITLES)
FAMILY_IDS = ("interdisciplinary-knowledge", "communication-business")
# Career and skill roadmap courses. Their sidebar folders are not declared in setup/session-folders.json:
# the shared session-folders planner caps one app at 40 folders and the other courses already use 32.
# The gateway creates "Learning Hub/Courses/<title>/Tutor chats" on the first tutor session instead.
ROADMAP_IDS = (
    "git-github-from-zero", "linux-from-zero", "docker-from-zero", "aws-cloud-foundations",
    "ai-engineer-from-zero", "data-analyst-from-zero", "machine-learning-from-zero",
    "ai-data-scientist-from-zero", "full-stack-from-zero", "rust-from-zero", "ios-swift-from-zero",
    "ux-design-from-zero", "system-design-from-zero", "oncall-incident-response", "aws-cdk-cloudformation",
    "typescript-from-zero", "algorithms-timed-drills", "behavioral-interviews-star", "product-management-craft",
)
DECLARED_FOLDER_IDS = tuple(c for c in COURSES if c not in ROADMAP_IDS)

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
