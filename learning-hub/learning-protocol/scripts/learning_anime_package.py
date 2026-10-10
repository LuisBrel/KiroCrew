#!/usr/bin/env python3
"""Seal a rendered anime candidate into the existing local media registrar format."""
import argparse
import hashlib
import html
import json
import shutil
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def srt_to_vtt(text):
    """Convert bounded, ordered SRT cues without introducing caption markup."""
    result = ["WEBVTT\n"]
    previous = -1
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = block.splitlines()
        if not lines:
            continue
        if lines[0].isdigit():
            lines = lines[1:]
        match = re.fullmatch(r"(\d{2}:\d{2}:\d{2}),([0-9]{3}) --> (\d{2}:\d{2}:\d{2}),([0-9]{3})", lines[0])
        if not match or len(lines) < 2:
            raise ValueError("Invalid SRT cue")
        def seconds(stamp, milliseconds):
            hour, minute, second = map(int, stamp.split(":"))
            if minute >= 60 or second >= 60:
                raise ValueError("Invalid caption time")
            return hour * 3600 + minute * 60 + second + int(milliseconds) / 1000
        begin, finish = seconds(*match.groups()[:2]), seconds(*match.groups()[2:])
        if begin < previous or finish <= begin:
            raise ValueError("Unordered caption cue")
        previous = finish
        result.append(lines[0].replace(",", ".") + "\n" + "\n".join(html.escape(line) for line in lines[1:]) + "\n")
    return "\n".join(result)

LEARNER_HEADINGS = {
    "arrival": "What is a fair share?",
    "transfer": "Keep the total unchanged",
    "count": "Count the tiles and teams",
    "redistribute": "Make the groups equal",
    "formula": "Calculate and check the mean",
    "practice": "Try a new example",
}

def html_page(lesson, cues=None):
    import math
    timing = {s["id"]: s for s in (cues or {}).get("scenes", [])}
    chapters, sections, data = [], [], []
    previous = -1
    for index, scene in enumerate(lesson["scenes"]):
        start = timing.get(scene.get("id"), {}).get("start")
        if start is not None:
            if isinstance(start, bool) or not isinstance(start, (int, float)) or not math.isfinite(start) or start < 0 or start < previous:
                raise ValueError("Invalid chapter time")
            previous = start
        heading, narration = html.escape(scene["heading"]), html.escape(scene["narration"])
        stamp = f"{int(start)//60}:{int(start)%60:02d}" if start is not None else "Transcript"
        chapters.append(f'<button type="button" class="chapter" data-index="{index}" aria-controls="lesson-video"><span>{index+1:02d} · {stamp}</span>{heading}</button>')
        sections.append(f'<section id="scene-{index}"><h3>{heading}</h3><p>{narration}</p></section>')
        data.append({"start": start})
    payload = json.dumps(data, allow_nan=False).replace("<", "\\u003c")
    title = html.escape(lesson["title"])
    return """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>""" + title + """</title><style>
*{box-sizing:border-box}body{margin:0;background:#edf1f5;color:#203047;font:17px/1.65 system-ui,sans-serif}main{max-width:1440px;margin:auto;padding:clamp(16px,4vw,56px)}h1{font-size:clamp(28px,4vw,46px);line-height:1.15;margin:12px 0 20px}h2,h3{line-height:1.3}.eyebrow{color:#6851a5;font-weight:750;letter-spacing:.09em;text-transform:uppercase;font-size:13px}.layout{display:grid;grid-template-columns:minmax(0,2fr) minmax(260px,1fr);gap:24px}.panel{background:white;border:1px solid #d7e0e9;border-radius:20px;padding:24px;box-shadow:0 8px 28px #24364b08}video{display:block;width:100%;border-radius:12px;background:#172236}.chapter{display:block;width:100%;text-align:left;border:1px solid #d9e0ea;background:#f6f8fb;color:inherit;padding:13px 16px;margin:10px 0;border-radius:12px;cursor:pointer}.chapter span{display:block;color:#6a568f;font-size:13px;font-weight:700}.chapter[aria-current=true]{border:2px solid #7052a7;background:#f0ebfa}button,input,select{font:inherit}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #2869b8;outline-offset:3px}.controls{display:flex;gap:16px;flex-wrap:wrap;align-items:center;margin:18px 0}select,input{padding:9px;border:1px solid #9caec0;border-radius:8px}input{width:120px}.check{background:#554184;color:white;border:0;border-radius:9px;padding:10px 18px;cursor:pointer}.muted{color:#52647a;font-size:14px}.exercise{margin-top:24px}#feedback{min-height:2em;font-weight:600}details{margin-top:24px}summary{cursor:pointer;font-weight:700}section[id]{scroll-margin-top:20px;border-top:1px solid #e3e8ee;margin-top:20px}a{color:#315f98}@media(max-width:820px){.layout{grid-template-columns:1fr}.panel{padding:18px}}
</style></head><body><main><p class="eyebrow">Learning Protocol · Watch, explore, practise</p><h1>""" + title + """</h1><p class="muted">Standalone candidate preview. Full visual and listening review pending. This is a prepared lesson, not a live chat stream. Watching and practice here do not record mastery.</p><div class="layout"><div><div class="panel"><video id="lesson-video" controls preload="metadata" playsinline src="explanation.mp4"><track kind="captions" label="English" srclang="en" src="audio/narration.vtt">Your browser cannot play this video. Use the transcript below.</video><div class="controls"><label for="speed">Playback speed</label><select id="speed"><option value="0.75">0.75×</option><option value="1" selected>1×</option><option value="1.25">1.25×</option><option value="1.5">1.5×</option></select><a href="audio/narration.srt">Download captions</a></div><p class="muted">Choose a chapter to seek; press Play when ready. Captions are also in the picture. If your browser blocks a local subtitle track, the transcript remains available.</p><p id="chapter-status" role="status" class="muted"></p></div><section class="panel exercise" aria-labelledby="exercise-title"><p class="eyebrow">Your turn</p><h2 id="exercise-title">Find a new fair share</h2><p>Three teams have <strong>3, 5 and 10 tiles</strong>. What is the mean number of tiles per team? Try it before checking.</p><form id="practice"><label for="answer">Mean: </label><input id="answer" name="answer" type="number" step="any" inputmode="decimal" required aria-describedby="answer-unit"><span id="answer-unit"> tiles per team</span> <button class="check" type="submit">Check my answer</button></form><p id="feedback" role="status" aria-live="polite"></p><p class="muted">Feedback stays on this page. It is not saved to your course record.</p></section></div><aside class="panel"><h2>Explore the lesson</h2><nav aria-label="Lesson chapters">""" + "".join(chapters) + """</nav></aside></div><details class="panel"><summary>Complete scene transcript</summary>""" + "".join(sections) + """</details></main><script type="application/json" id="chapter-data">""" + payload + """</script><script>
const video=document.getElementById('lesson-video');
const chapters=JSON.parse(document.getElementById('chapter-data').textContent);
const buttons=[...document.querySelectorAll('.chapter')];
buttons.forEach(button=>button.addEventListener('click',()=>{const i=Number(button.dataset.index),start=chapters[i].start;video.pause();if(start!==null){video.currentTime=start;document.getElementById('chapter-status').textContent='Chapter selected. Press Play to continue.';}else{document.querySelector('details').open=true;document.getElementById('scene-'+i).scrollIntoView({block:'start'});}buttons.forEach((b,n)=>b.setAttribute('aria-current',String(n===i)));}));
video.addEventListener('timeupdate',()=>{let current=-1;chapters.forEach((c,i)=>{if(c.start!==null&&c.start<=video.currentTime+0.04)current=i;});buttons.forEach((b,i)=>b.setAttribute('aria-current',String(i===current)));});
document.getElementById('speed').addEventListener('change',event=>{video.playbackRate=Number(event.target.value);});
document.getElementById('practice').addEventListener('submit',event=>{event.preventDefault();const value=document.getElementById('answer').value.trim(),answer=Number(value),feedback=document.getElementById('feedback');if(!value||!Number.isFinite(answer)){feedback.textContent='Enter a number first.';return;}feedback.textContent=(answer===6?'Correct. ':'Try again. ')+ '3 + 5 = 8. Then 8 + 10 = 18 tiles in total. Divide by the 3 teams: 18 ÷ 3 = 6 tiles per team. Check: 6 × 3 = 18 tiles.';});
</script></body></html>"""

def package(source, destination):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",required=True);p.add_argument("--output-dir",required=True);a=p.parse_args()
    print(json.dumps(package(a.source,a.output_dir),indent=2))
