---
name: clu-rag-plan-creator
description: >
  Creates a complete 9-note CLU-RAG learning notebook from any course PDF, book,
  or outline. Trigger when the user attaches a file and says "make a plan in clu-rag
  for this" or "create a notebook for X". Builds Roadmap + L1–L4 + Topics master +
  Tools + Skills + Methods notes, a per-subject xtracker.js, and a project
  instructions markdown — ready to drop into CLU-RAG.
tools:
  - Bash
  - Read
  - Write
  - Edit
---

# CLU-RAG Plan Creator Skill

## When to invoke
Trigger this skill when the user:
- Attaches a PDF / TXT / MD file AND asks to "make a plan", "create a notebook",
  or "add to clu-rag"
- Says something like "make a plan in clu-rag for this course"

---

## Step 0 — Backup first

```bash
: "${CLU_RAG_ROOT:?Set CLU_RAG_ROOT to your CLU-RAG checkout}"
cd "$CLU_RAG_ROOT"
TS=$(date +%Y%m%d_%H%M%S)
zip -r "$HOME/Documents/clu-rag-backup-${TS}.zip" . \
  --exclude "*/__pycache__/*" \
  --exclude "*/build/*" \
  --exclude "*/dist/*" \
  --exclude "*/data/webview/*"
echo "Backup: $HOME/Documents/clu-rag-backup-${TS}.zip"
```

---

## Step 1 — Read the source file

**PDF:**
```bash
py -c "
import fitz, sys, textwrap
doc = fitz.open(sys.argv[1])
pages = [p.get_text() for p in doc]
# Print first 8000 chars — enough for topic extraction
print(textwrap.shorten('\n'.join(pages), 8000, placeholder=' …'))
" "<FILE_PATH>"
```

**TXT / MD:** use the Read tool directly.

From the extracted text, identify:
- **Subject name** (e.g. "Machine Learning", "Spanish A1")
- **Subject slug** (snake_case, e.g. `machine_learning`, `spanish_a1`)
- **Subject emoji** (pick one relevant emoji)
- **4 learning levels** — divide content into beginner→advanced blocks:
  - L1: Foundations / Core concepts (≤ 25% of content)
  - L2: Essential skills / Core usage (25-50%)
  - L3: Advanced topics (50-75%)
  - L4: Expert / Specialisation (75-100%)
- For each level: 5–12 topic bullet points
- **Tools**: software, libraries, environments used in the subject
- **Skills**: practical abilities the learner develops
- **Methods**: techniques, algorithms, frameworks, workflows
- **Resources**: any books, courses, URLs mentioned in the source

---

## Step 2 — Generate the 9-note HTML content

Use the following templates. Replace `{{SUBJECT}}`, `{{SLUG}}`, `{{EMOJI}}`, and
the level/topic content with what you extracted.

### Template conventions
- Checkboxes: `<span class="{{SLUG}}tracker-status" data-topic="{{SCOPE}}-{{TOPIC_SLUG}}" contenteditable="false" style="cursor:pointer;user-select:none">⬜</span>`
- Progress bar: `<div class="{{SLUG}}tracker-progress" data-scope="{{SCOPE}}" data-total="{{N}}" data-label="{{LABEL}}"></div>`
- Math/formula inline: `<span class="note-math-inline">formula</span>`
- Code snippet: wrap in `<pre><code>…</code></pre>`
- Headings: `<h2>`, `<h3>`
- Section divider: `<hr>`

### Note 0 — Roadmap (position 0)
```html
<h2>{{EMOJI}} {{SUBJECT}} — Roadmap</h2>
<p>Overall progress across all levels:</p>
<div class="{{SLUG}}tracker-progress" data-scope="all" data-total="{{TOTAL_TOPICS}}" data-label="Total progress"></div>
<hr>
<h3>Level breakdown</h3>
<table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
  <thead><tr><th>Level</th><th>Focus</th><th>Topics</th><th>Progress</th></tr></thead>
  <tbody>
    <tr><td>L1</td><td>{{L1_TITLE}}</td><td>{{L1_COUNT}}</td><td><div class="{{SLUG}}tracker-progress" data-scope="l1" data-total="{{L1_COUNT}}" data-label="L1"></div></td></tr>
    <tr><td>L2</td><td>{{L2_TITLE}}</td><td>{{L2_COUNT}}</td><td><div class="{{SLUG}}tracker-progress" data-scope="l2" data-total="{{L2_COUNT}}" data-label="L2"></div></td></tr>
    <tr><td>L3</td><td>{{L3_TITLE}}</td><td>{{L3_COUNT}}</td><td><div class="{{SLUG}}tracker-progress" data-scope="l3" data-total="{{L3_COUNT}}" data-label="L3"></div></td></tr>
    <tr><td>L4</td><td>{{L4_TITLE}}</td><td>{{L4_COUNT}}</td><td><div class="{{SLUG}}tracker-progress" data-scope="l4" data-total="{{L4_COUNT}}" data-label="L4"></div></td></tr>
  </tbody>
</table>
<hr>
<h3>Resources</h3>
<ul>{{RESOURCE_LI_ITEMS}}</ul>
```

### Notes 1–4 — Level notes (position 1–4)
```html
<h2>{{EMOJI}} {{SUBJECT}} — L{{N}}: {{LN_TITLE}}</h2>
<div class="{{SLUG}}tracker-progress" data-scope="l{{N}}" data-total="{{LN_COUNT}}" data-label="L{{N}} progress"></div>
<hr>
<table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
  <thead><tr><th>Status</th><th>Topic</th><th>Notes</th></tr></thead>
  <tbody>
    <!-- repeat for each topic: -->
    <tr>
      <td><span class="{{SLUG}}tracker-status" data-topic="l{{N}}-{{topic_slug}}" contenteditable="false" style="cursor:pointer;user-select:none">⬜</span></td>
      <td>{{Topic Name}}</td>
      <td></td>
    </tr>
  </tbody>
</table>
```

### Note 5 — Topics master (position 5)
List ALL topics across all levels in one flat table with level column.
```html
<h2>{{EMOJI}} {{SUBJECT}} — Topics Master</h2>
<div class="{{SLUG}}tracker-progress" data-scope="all" data-total="{{TOTAL_TOPICS}}" data-label="All topics"></div>
<hr>
<table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
  <thead><tr><th>Status</th><th>Level</th><th>Topic</th><th>Category</th></tr></thead>
  <tbody>
    <!-- all topics from L1–L4 -->
  </tbody>
</table>
```

### Note 6 — Tools (position 6)
```html
<h2>🔧 {{SUBJECT}} — Tools</h2>
<table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
  <thead><tr><th>Status</th><th>Tool</th><th>Purpose</th><th>Docs / Install</th></tr></thead>
  <tbody>
    <tr>
      <td><span class="{{SLUG}}tracker-status" data-topic="tool-{{tool_slug}}" contenteditable="false" style="cursor:pointer;user-select:none">⬜</span></td>
      <td><strong>{{Tool Name}}</strong></td>
      <td>{{Purpose}}</td>
      <td></td>
    </tr>
  </tbody>
</table>
```

### Note 7 — Skills (position 7)
```html
<h2>🎯 {{SUBJECT}} — Skills</h2>
<table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
  <thead><tr><th>Status</th><th>Skill</th><th>Level</th><th>Practice idea</th></tr></thead>
  <tbody>
    <tr>
      <td><span class="{{SLUG}}tracker-status" data-topic="skill-{{skill_slug}}" contenteditable="false" style="cursor:pointer;user-select:none">⬜</span></td>
      <td>{{Skill}}</td>
      <td>L{{N}}</td>
      <td></td>
    </tr>
  </tbody>
</table>
```

### Note 8 — Methods (position 8)
```html
<h2>⚙️ {{SUBJECT}} — Methods &amp; Patterns</h2>
<table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
  <thead><tr><th>Status</th><th>Method / Pattern</th><th>When to use</th><th>Example</th></tr></thead>
  <tbody>
    <tr>
      <td><span class="{{SLUG}}tracker-status" data-topic="method-{{method_slug}}" contenteditable="false" style="cursor:pointer;user-select:none">⬜</span></td>
      <td>{{Method}}</td>
      <td></td>
      <td></td>
    </tr>
  </tbody>
</table>
```

---

## Step 3 — Write the Python seed script and run it

Write a file at `/tmp/clu_plan_seed_{{SLUG}}.py`, then execute it.

```python
# /tmp/clu_plan_seed_{{SLUG}}.py
import sys, os
from pathlib import Path
import os
sys.path.insert(0, str(Path(os.environ['CLU_RAG_ROOT']).expanduser().resolve()))
from app.db.models import get_db, Notebook, Note

NOTEBOOK_NAME = "{{EMOJI}} {{SUBJECT}}"
NOTEBOOK_ICON = "{{EMOJI}}"
NOTES = [
    {"title": "Roadmap",       "position": 0, "content": """{{ROADMAP_HTML}}"""},
    {"title": "L1 — {{L1_TITLE}}", "position": 1, "content": """{{L1_HTML}}"""},
    {"title": "L2 — {{L2_TITLE}}", "position": 2, "content": """{{L2_HTML}}"""},
    {"title": "L3 — {{L3_TITLE}}", "position": 3, "content": """{{L3_HTML}}"""},
    {"title": "L4 — {{L4_TITLE}}", "position": 4, "content": """{{L4_HTML}}"""},
    {"title": "Topics master", "position": 5, "content": """{{TOPICS_HTML}}"""},
    {"title": "Tools",         "position": 6, "content": """{{TOOLS_HTML}}"""},
    {"title": "Skills",        "position": 7, "content": """{{SKILLS_HTML}}"""},
    {"title": "Methods",       "position": 8, "content": """{{METHODS_HTML}}"""},
]

db = get_db()
try:
    nb = Notebook(name=NOTEBOOK_NAME, icon=NOTEBOOK_ICON, position=999)
    db.add(nb)
    db.flush()
    for nd in NOTES:
        n = Note(notebook_id=nb.id, title=nd["title"],
                 content=nd["content"], position=nd["position"])
        db.add(n)
    db.commit()
    print(f"Created notebook id={nb.id}: {NOTEBOOK_NAME} with {len(NOTES)} notes")
finally:
    db.close()
```

Run it:
```bash
py /tmp/clu_plan_seed_{{SLUG}}.py
```

---

## Step 4 — Generate the xtracker.js

Write to `$CLU_RAG_ROOT/ui/js/modules/{{SLUG}}_tracker.js`.

Use `german_tracker.js` as the canonical template. Replace:
- `GermanTracker` → `{{PascalSlug}}Tracker`
- `window.GermanTracker` → `window.{{PascalSlug}}Tracker`
- `'clu_rag_german_progress'` → `'clu_rag_{{SLUG}}_progress'`
- `.gtracker-status` → `.{{SLUG}}tracker-status`
- `.gtracker-progress` → `.{{SLUG}}tracker-progress`
- gradient: pick a colour matching the subject (green=German kept, blue for tech,
  orange for math, purple for languages, teal for science, etc.)

Example gradient replacements:
- Tech/CS:     `#3b82f6,#2563eb`   (blue)
- Math:        `#f59e0b,#d97706`   (amber)
- Language:    `#a855f7,#9333ea`   (purple)
- Science:     `#14b8a6,#0d9488`   (teal)
- Business:    `#ef4444,#dc2626`   (red)
- Art/Design:  `#ec4899,#db2777`   (pink)

Read the template:
```bash
cat "$CLU_RAG_ROOT/ui/js/modules/german_tracker.js"
```
Then write the new file with all substitutions applied.

---

## Step 5 — Register the tracker in index.html

In `$CLU_RAG_ROOT/ui/index.html`, find the line:
```html
<script src="js/modules/german_tracker.js"></script>
```
Add directly after it:
```html
<script src="js/modules/{{SLUG}}_tracker.js"></script>
```

---

## Step 6 — Generate project instructions markdown

Write to `~/.claude/skills/clu-rag-{{SLUG}}-instructions.md`:

```markdown
---
name: clu-rag-{{SLUG}}-instructions
description: >
  Project context for studying {{SUBJECT}} inside CLU-RAG.
  Encodes topic order, resources, and idioms for this subject.
metadata:
  type: project
---

# {{EMOJI}} {{SUBJECT}} — CLU-RAG Project Instructions

## Subject overview
{{2–3 sentence summary of what this subject is and why the learner is studying it}}

## Notebook structure
The {{SUBJECT}} notebook in CLU-RAG has 9 notes following the standard pattern:
| Position | Note | Purpose |
|---|---|---|
| 0 | Roadmap | Overview + progress bars across all levels |
| 1 | L1 — {{L1_TITLE}} | {{L1_COUNT}} foundational topics |
| 2 | L2 — {{L2_TITLE}} | {{L2_COUNT}} core topics |
| 3 | L3 — {{L3_TITLE}} | {{L3_COUNT}} advanced topics |
| 4 | L4 — {{L4_TITLE}} | {{L4_COUNT}} expert topics |
| 5 | Topics master | All topics in one flat view |
| 6 | Tools | Software + libraries used |
| 7 | Skills | Practical abilities to build |
| 8 | Methods | Techniques + patterns |

## Topic order & progression
{{Briefly describe the recommended learning sequence}}

## Key resources
{{List books, courses, URLs from the source material}}

## Subject idioms & conventions
{{Any domain-specific conventions: naming, notation, etc.}}

## Tracker
- localStorage key: `clu_rag_{{SLUG}}_progress`
- CSS class prefix: `{{SLUG}}tracker-`
- JS global: `window.{{PascalSlug}}Tracker`

## How to help with this subject
When the user asks for help with {{SUBJECT}} in CLU-RAG:
1. Check which level they are on (check L1–L4 note content)
2. Reference the topic order above for sequencing advice
3. Suggest practice exercises aligned with the Skills note
4. Use notation from the Methods note when explaining techniques
```

---

## Step 7 — Relaunch the app

```bash
pkill -f "python main.py" 2>/dev/null; sleep 1
: "${CLU_RAG_ROOT:?Set CLU_RAG_ROOT to your CLU-RAG checkout}"
cd "$CLU_RAG_ROOT" && python main.py &
sleep 2
echo "App relaunched — open Notes to see the new notebook"
```

---

## Completion summary

Tell the user:
1. Which notebook was created (name + note count)
2. Path to the xtracker.js
3. Path to the project instructions file
4. Hard-refresh instructions: on phone, Settings → Safari → Clear History & Website Data,
   then re-open the CLU-RAG LAN URL. On desktop, Cmd+Shift+R or just restart the app.
