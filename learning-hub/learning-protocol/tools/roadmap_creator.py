#!/usr/bin/env python3
"""CLU-RAG Roadmap Plan Creator - Enhanced.
Reads actual course content (transcripts, COURSE_PROJECT.md, PDFs) to generate rich CLU-RAG notebooks.
Usage: python3 tools/roadmap_creator.py <course_slug>
"""

import os, sys, re
from pathlib import Path

# Emoji banners below must not crash on a Windows cp1252 console. Reconfigure stdout/
# stderr to UTF-8 (with a safe replacement fallback) before printing anything.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

UNI_ROOT = str(Path(__file__).resolve().parents[1])
if UNI_ROOT not in sys.path:
    sys.path.insert(0, UNI_ROOT)
from tools.gen_utils import get_course_path, get_roadmap_dir, list_available_courses

COURSE_REGISTRY = {
    "artificial_intelligence": {"name":"Artificial Intelligence","code":"DLBDSEAIS01","emoji":"\U0001f916","grad":("#3b82f6","#2563eb")},
    "cloud_computing": {"name":"Cloud Computing","code":"DLBDSCC01","emoji":"\u2601\ufe0f","grad":("#3b82f6","#2563eb")},
    "statistics": {"name":"Statistics","code":"DLBDSSPDS01-01","emoji":"\U0001f4ca","grad":("#f59e0b","#d97706")},
}


def scan_course_materials(slug):
    """Scan course folder. Returns dict with file lists, content, and COURSE_PROJECT structure."""
    course_path = get_course_path(slug)
    info = {"txt_files":[],"md_files":[],"pdf_files":[],"total_size_kb":0,
            "txt_content":{}, "course_structure":None, "path":course_path,
            "has_course_project":False}
    if not os.path.isdir(course_path): return info
    # Read COURSE_PROJECT.md first
    cp_path = os.path.join(course_path, "COURSE_PROJECT.md")
    if os.path.isfile(cp_path):
        info["has_course_project"] = True
        info["course_structure"] = parse_course_project(cp_path)
    for root, dirs, files in os.walk(course_path):
        dirs[:] = [
            d for d in dirs
            if not d.startswith(".")
            and d not in {"study_outputs", "__pycache__", ".study_cache", "generated"}
        ]
        for f in files:
            if f.startswith("."): continue
            fp = os.path.join(root, f)
            try: info["total_size_kb"] += os.path.getsize(fp)//1024
            except OSError: pass
            lf = f.lower()
            if lf.endswith(".txt"):
                info["txt_files"].append(fp)
                # Read content (first 2000 chars)
                try:
                    with open(fp, "r", encoding="utf-8", errors="replace") as tf:
                        info["txt_content"][fp] = tf.read(2000)
                except: pass
            elif lf.endswith(".md"):
                info["md_files"].append(fp)
            elif lf.endswith(".pdf"): info["pdf_files"].append(fp)
    return info


def parse_course_project(cp_path):
    """Parse COURSE_PROJECT.md to extract unit/section structure."""
    try:
        with open(cp_path, "r", encoding="utf-8") as f:
            text = f.read()
    except: return None
    m = re.search(r"## Required structure\s*\n(.*?)(?=\n## |\Z)", text, re.DOTALL)
    if not m: return None
    section_text = m.group(1)
    units = []
    current_unit = None
    for line in section_text.split("\n"):
        line = line.strip()
        if not line: continue
        m_top = re.match(r"^(\d+)\.\s+(.+)$", line)
        m_sub = re.match(r"^[-*]\s*(\d+\.\d+)\s+(.+)$", line)
        if m_top:
            num, title = m_top.group(1), m_top.group(2).strip()
            if "." not in num and len(num) <= 2:
                if current_unit: units.append(current_unit)
                current_unit = {"number": num, "title": title, "sections": []}
        elif m_sub and current_unit:
            num, title = m_sub.group(1), m_sub.group(2).strip()
            current_unit["sections"].append({"number": num, "title": title})
    if current_unit: units.append(current_unit)
    return units if units else None


def extract_topics(slug, info):
    """Extract topics from actual transcript content + COURSE_PROJECT.md structure."""
    topics = []
    # First, try COURSE_PROJECT.md structure
    struct = info.get("course_structure")
    if struct:
        for unit in struct:
            utopics = []
            for sec in unit["sections"]:
                utopics.append(sec["title"])
            if not utopics:
                utopics = [unit["title"]]
            topics.append(("Unit %s: %s" % (unit["number"], unit["title"]), utopics))
    # Then supplement with transcript topics
    if not topics and info["txt_content"]:
        seen = set()
        for fp, content in sorted(info["txt_content"].items()):
            name = os.path.splitext(os.path.basename(fp))[0]
            if name.startswith("en-"):
                name = name[3:]
            # Extract first meaningful sentence as description
            desc = name
            if content:
                sentences = re.split(r"[.!?]+", content[:500])
                for s in sentences:
                    s = s.strip()
                    if len(s) > 30 and len(s) < 200:
                        desc = s[:120]
                        break
            parts = name.split(" - ", 1)
            unit_hint = parts[0].strip() if len(parts) == 2 else "Topics"
            if unit_hint not in seen:
                seen.add(unit_hint)
                related = []
                for fp2, c2 in sorted(info["txt_content"].items()):
                    n2 = os.path.splitext(os.path.basename(fp2))[0]
                    if n2.startswith("en-"): n2 = n2[3:]
                    if unit_hint in os.path.basename(fp2) or unit_hint.lower() in n2.lower():
                        sp = n2.split(" - ", 1)
                        related.append(sp[1] if len(sp) == 2 else n2)
                topics.append((unit_hint, related[:8]))
    # Fallback: filename-based
    if not topics:
        seen = set()
        for txt in info["txt_files"]:
            name = os.path.splitext(os.path.basename(txt))[0]
            if name.startswith("en-"): name = name[3:]
            parts = name.split(" - ", 1)
            uh = parts[0].strip() if len(parts) == 2 else name.strip()
            if uh not in seen:
                seen.add(uh)
                rel = []
                for t in info["txt_files"]:
                    if uh in os.path.basename(t):
                        bn = os.path.splitext(os.path.basename(t))[0]
                        if bn.startswith("en-"): bn = bn[3:]
                        sp2 = bn.split(" - ", 1)
                        rel.append(sp2[1] if len(sp2) == 2 else bn)
                topics.append((uh, rel[:8]))
    return topics


def generate_roadmap_html(slug, info, topics):
    reg = COURSE_REGISTRY.get(slug, {"name":slug.replace("_"," ").title(),"code":"","emoji":"\U0001f4da","grad":("#3b82f6","#2563eb")})
    emoji, subject = reg["emoji"], reg["name"]
    g1, g2 = reg["grad"]
    total = len(topics)
    l1e = max(1, total // 4)
    l2e = max(l1e + 1, total // 2)
    l3e = max(l2e + 1, 3 * total // 4)
    l1, l2 = topics[:l1e], topics[l1e:l2e]
    l3, l4 = topics[l2e:l3e], topics[l3e:]
    tc = sum(len(ut) for _, ut in topics)

    def render(lvl_topics, prefix):
        lines = []
        for uname, utopics in lvl_topics:
            lines.append("<h3>%s</h3>" % uname)
            for t in utopics:
                ts = t.lower().replace(" ","_").replace("'","").replace("(","").replace(")","")[:40]
                lines.append('<p><span class="%stracker-status" data-topic="%s-%s" contenteditable="false" style="cursor:pointer">\u2b1c</span> %s</p>' % (slug, prefix, ts, t))
        return "\n".join(lines)

    # Read content snippets for the summary section
    snippets = []
    for fp, content in list(info.get("txt_content", {}).items())[:5]:
        name = os.path.splitext(os.path.basename(fp))[0]
        if name.startswith("en-"): name = name[3:]
        if content:
            sents = re.split(r"[.!?]+", content[:400])
            for s in sents:
                s = s.strip()
                if 30 < len(s) < 250:
                    snippets.append((name, s[:200]))
                    break

    parts = []
    parts.append('<h2>%s %s - Roadmap</h2>' % (emoji, subject))
    parts.append('<p><strong>Total topics:</strong> %d | <strong>Source files:</strong> %d transcripts + %d PDFs</p>' % (tc, len(info["txt_files"]), len(info["pdf_files"])))
    if info.get("has_course_project"):
        parts.append('<p>\u2705 COURSE_PROJECT.md found - structure-based organization</p>')
    parts.append('<hr><h3>Level Breakdown</h3><table>')
    parts.append('<tr><th>Level</th><th>Focus</th><th>Topics</th></tr>')
    for label, lvl, name in [("L1",l1,"Foundations"),("L2",l2,"Core Skills"),("L3",l3,"Advanced"),("L4",l4,"Expert")]:
        parts.append('<tr><td><b>%s</b></td><td>%s</td><td>%d</td></tr>' % (label,name,sum(len(ut) for _,ut in lvl)))
    parts.append('</table><hr>')

    icons = ["\U0001f4d8","\U0001f4d7","\U0001f4d9","\U0001f4d5"]
    inames = ["Foundations","Essential Skills","Advanced Topics","Expert"]
    for i,(label,lvl) in enumerate([("L1",l1),("L2",l2),("L3",l3),("L4",l4)]):
        parts.append('<h2>%s %s - %s</h2>' % (icons[i],label,inames[i]))
        parts.append(render(lvl, label.lower()))
        parts.append('<hr>')

    parts.append('<h2>\U0001f4cb %s - All Topics</h2>' % subject)
    parts.append(render(topics, "master"))
    parts.append('<hr>')

    # Content previews
    if snippets:
        parts.append('<h2>\U0001f4d6 Content Previews</h2>')
        for name, snippet in snippets:
            parts.append('<p><strong>%s:</strong> %s...</p>' % (name, snippet))
        parts.append('<hr>')

    parts.append('<h2>\U0001f6e0 Tools</h2><ul><li>Python 3.x</li><li>Jupyter / VS Code</li></ul><hr>')
    parts.append('<h2>\U0001f3af Skills</h2><ul><li>Analysis</li><li>Application</li><li>Critical thinking</li></ul><hr>')
    parts.append('<h2>\U0001f4d0 Methods</h2><ul>')
    for _,ut in topics:
        for t in ut[:3]:
            parts.append('<li>%s</li>' % t)
    parts.append('</ul>')
    return "\n".join(parts)


def generate_xtracker_js(slug, info):
    reg = COURSE_REGISTRY.get(slug, {"name":slug.replace("_"," ").title(),"grad":("#3b82f6","#2563eb")})
    pascal = "".join(w.capitalize() for w in slug.split("_"))
    js = []
    js.append("// %s - Progress Tracker" % reg["name"])
    js.append("// localStorage: clu_rag_%s_progress" % slug)
    js.append("// Global: window.%sTracker" % pascal)
    js.append("(function(){")
    js.append("var KEY='clu_rag_%s_progress';" % slug)
    js.append("var CLS='%stracker-status';" % slug)
    js.append("var EM={none:'\u2b1c',done:'\u2705',partial:'\U0001f7e8'};")
    js.append("var p={};")
    js.append("function ld(){try{var r=localStorage.getItem(KEY);p=r?JSON.parse(r):{};}catch(e){p={};}}")
    js.append("function sv(){localStorage.setItem(KEY,JSON.stringify(p));}")
    js.append("function tg(id){var c=p[id]||'none';p[id]=c==='none'?'done':c==='done'?'partial':'none';sv();up();}")
    js.append("function up(){var es=document.querySelectorAll('.'+CLS);for(var i=0;i<es.length;i++){var e=es[i];e.textContent=EM[p[e.dataset.topic]||'none']||EM.none;}}")
    js.append("ld();")
    js.append("document.addEventListener('DOMContentLoaded',function(){var es=document.querySelectorAll('.'+CLS);for(var i=0;i<es.length;i++){(function(e){e.addEventListener('click',function(){tg(e.dataset.topic);});})(es[i]);}up();});")
    js.append("window.%sTracker={ld:ld,sv:sv,tg:tg,up:up,get:function(){return p;},reset:function(){p={};sv();up();}};" % pascal)
    js.append("})();")
    return "\n".join(js)


def generate_project_instructions(slug, info):
    reg = COURSE_REGISTRY.get(slug, {"name":slug.replace("_"," ").title(),"code":"","emoji":"\U0001f4da"})
    emoji, subject = reg["emoji"], reg["name"]
    pascal = "".join(w.capitalize() for w in slug.split("_"))
    lines = []
    lines.append("---")
    lines.append("name: clu-rag-%s-instructions" % slug)
    lines.append("description: >")
    lines.append("  Project context for studying %s inside CLU-RAG." % subject)
    lines.append("metadata:")
    lines.append("  type: project")
    lines.append("---")
    lines.append("")
    lines.append("# %s %s - CLU-RAG Instructions" % (emoji, subject))
    lines.append("")
    lines.append("**Course code:** %s" % reg.get("code","N/A"))
    lines.append("**Sources:** %d transcripts, %d PDFs" % (len(info["txt_files"]), len(info["pdf_files"])))
    if info.get("has_course_project"):
        lines.append("**Structure:** From COURSE_PROJECT.md")
    lines.append("")
    lines.append("## Notebook (9 notes)")
    for pos, note, purpose in [("0","Roadmap","Overview"),("1","L1","Foundations"),("2","L2","Core"),("3","L3","Advanced"),("4","L4","Expert"),("5","Topics","Master"),("6","Tools","Software"),("7","Skills","Abilities"),("8","Methods","Techniques")]:
        lines.append("| %s | %s | %s |" % (pos, note, purpose))
    lines.append("")
    lines.append("## Tracker")
    lines.append("- localStorage: `clu_rag_%s_progress`" % slug)
    lines.append("- CSS: `%stracker-`" % slug)
    lines.append("- JS: `window.%sTracker`" % pascal)
    return "\n".join(lines)


def generate_summary_md(slug, info, topics):
    reg = COURSE_REGISTRY.get(slug, {"name":slug.replace("_"," ").title(),"code":"","emoji":"\U0001f4da"})
    emoji, subject = reg["emoji"], reg["name"]
    tc = sum(len(t) for _, t in topics)
    lines = []
    lines.append("# %s %s - Roadmap Summary" % (emoji, subject))
    lines.append("")
    lines.append("**Topics:** %d | **Transcripts:** %d | **PDFs:** %d | **Code:** %s" % (tc, len(info["txt_files"]), len(info["pdf_files"]), reg.get("code","N/A")))
    if info.get("has_course_project"):
        lines.append("**Structure source:** COURSE_PROJECT.md")
    lines.append("")
    lines.append("## Level Distribution")
    total = len(topics)
    for label, start, end, name in [("L1",0,max(1,total//4),"Foundations"),("L2",max(1,total//4),max(total//4+1,total//2),"Essential"),("L3",max(total//4+1,total//2),max(total//2+1,3*total//4),"Advanced"),("L4",max(total//2+1,3*total//4),total,"Expert")]:
        section = topics[start:end]
        cnt = sum(len(t) for _, t in section)
        lines.append("### %s - %s (%d topics)" % (label, name, cnt))
        for uname, ut in section:
            lines.append("- **%s**" % uname)
            for t in ut:
                lines.append("  - [ ] %s" % t)
        lines.append("")
    # Content snippets
    if info.get("txt_content"):
        lines.append("## Content Previews")
        for fp, content in list(info["txt_content"].items())[:5]:
            name = os.path.splitext(os.path.basename(fp))[0]
            if name.startswith("en-"): name = name[3:]
            if content:
                sents = re.split(r"[.!?]+", content[:400])
                for s in sents:
                    s = s.strip()
                    if 30 < len(s) < 200:
                        lines.append("- **%s:** %s..." % (name, s[:150]))
                        break
        lines.append("")
    lines.append("## Output Files")
    lines.append("| File | Purpose |")
    lines.append("|---|---|")
    lines.append("| `roadmap.html` | 9-note CLU-RAG notebook |")
    lines.append("| `xtracker.js` | Progress tracker |")
    lines.append("| `project_instructions.md` | CLU-RAG skill |")
    lines.append("| `SUMMARY.md` | This file |")
    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 tools/roadmap_creator.py <course_slug>")
        print("Available:")
        for c in list_available_courses():
            print("  - " + c)
        sys.exit(1)
    slug = sys.argv[1]
    course_path = get_course_path(slug)
    if not os.path.isdir(course_path):
        print("Not found: " + slug)
        sys.exit(1)
    reg = COURSE_REGISTRY.get(slug, {"name":slug.replace("_"," ").title(),"emoji":"\U0001f4da"})
    print()
    print("=" * 60)
    print("  %s CLU-RAG Roadmap - %s" % (reg["emoji"], reg["name"]))
    print("=" * 60)
    print()
    print("[1/4] Scanning materials...")
    info = scan_course_materials(slug)
    cp_status = " (COURSE_PROJECT.md found)" if info.get("has_course_project") else ""
    print("  %d transcripts, %d PDFs%s (%d KB)" % (
        len(info["txt_files"]), len(info["pdf_files"]), cp_status, info["total_size_kb"]))
    print("[2/4] Extracting topic structure...")
    topics = extract_topics(slug, info)
    tc = sum(len(t) for _, t in topics)
    print("  %d units, %d topics" % (len(topics), tc))
    print("[3/4] Generating files...")
    out_dir = get_roadmap_dir(slug)
    for name, func, needs_topics in [
        ("roadmap.html", generate_roadmap_html, True),
        ("xtracker.js", generate_xtracker_js, False),
        ("project_instructions.md", generate_project_instructions, False),
        ("SUMMARY.md", generate_summary_md, True),
    ]:
        content = func(slug, info, topics) if needs_topics else func(slug, info)
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            f.write(content)
        print("  OK " + name)
    print()
    print("[4/4] Done!")
    print("  " + out_dir + "/")
    print("    roadmap.html, xtracker.js, project_instructions.md, SUMMARY.md")
    print("=" * 60)
    print()


if __name__ == "__main__":
    main()
