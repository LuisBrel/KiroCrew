#!/usr/bin/env python3
"""Summarise the locally transcribed Radio Syntea episodes.

The transcript is local Whisper output, not the published transcript. It is useful
for aggregate style and repetition evidence, not for quoting fine-grained facts.
"""
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRANSCRIPTS = ROOT / "transcripts"
DOWNLOADS = Path("/Users/luisbrel/Downloads")
STOP = set("""a an and are as at be been but by can could did do does for from had has have he her here him his how i if in into is it its just like me more most my no not of on one or our out she so some than that the their them then there these they this to two up us was we were what when where which who why will with would you your""".split())
FILLERS = (
    "you know", "i mean", "kind of", "sort of", "right", "okay", "so", "interesting",
    "exactly", "yeah", "wow", "good question", "that's right", "that is right",
)
RECAPS = ("let us recap", "let's recap", "quick recap", "to sum up", "in summary", "we covered")
INTROS = ("welcome to", "so glad you are here", "happy to be here", "today we are")
EXAMPLES = ("for example", "for instance", "think of", "imagine", "it is like", "it's like",
            "analogy", "concrete example")


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(out.stdout.strip())


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower())


def ngrams(tokens: list[str], n: int) -> list[tuple[str, ...]]:
    return [tuple(tokens[i:i + n]) for i in range(max(0, len(tokens) - n + 1))]


def analyse():
    episodes = []
    patterns = Counter()
    for path in sorted(TRANSCRIPTS.glob("episode-*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        number = int(record["episode"])
        text = re.sub(r"^AI generated\.\s*", "", record["text"].strip(), flags=re.I)
        title = re.sub(r"^Introduction to Computer Vision - Episode \d+ - AI generated - ", "", record["file"])
        title = path.stem if not title else title.removesuffix(".mp3")
        lower = text.lower()
        toks = words(text)
        content = [token for token in toks if token not in STOP]
        seqs = ngrams(toks, 8)
        patterns.update(seqs)
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        audio = DOWNLOADS / record["file"]
        seconds = duration(audio) if audio.is_file() else None
        episodes.append({
            "episode": number,
            "title": title,
            "duration_seconds": round(seconds, 2) if seconds else None,
            "duration_minutes": round(seconds / 60, 2) if seconds else None,
            "words": len(toks),
            "words_per_minute": round(len(toks) / (seconds / 60), 1) if seconds else None,
            "sentences": len(sentences),
            "average_sentence_words": round(sum(len(words(s)) for s in sentences) / max(1, len(sentences)), 1),
            "questions": text.count("?"),
            "numbers": len(re.findall(r"\b\d+(?:\.\d+)?\b", text)),
            "content_word_types": len(set(content)),
            "top_content_terms": Counter(content).most_common(12),
            "filler_counts": {term: len(re.findall(r"\b" + re.escape(term) + r"\b", lower))
                              for term in FILLERS},
            "intro_signals": {term: len(re.findall(re.escape(term), lower)) for term in INTROS},
            "recap_signals": {term: len(re.findall(re.escape(term), lower)) for term in RECAPS},
            "example_signals": {term: len(re.findall(re.escape(term), lower)) for term in EXAMPLES},
            "8gram_tokens": len(seqs) * 8,
        })
    repeated = [{"phrase": " ".join(seq), "count": count} for seq, count in patterns.most_common(40) if count >= 3]
    total_repeat = sum(row["count"] * 8 for row in repeated)
    total_tokens = sum(row["8gram_tokens"] for row in episodes)
    signal_totals = {
        "intro": sum(sum(row["intro_signals"].values()) for row in episodes),
        "recap": sum(sum(row["recap_signals"].values()) for row in episodes),
        "example": sum(sum(row["example_signals"].values()) for row in episodes),
        "conversational_cues": sum(sum(row["filler_counts"].values()) for row in episodes),
    }
    summary = {
        "episodes": len(episodes),
        "total_minutes": round(sum(row["duration_minutes"] or 0 for row in episodes), 2),
        "minutes": {"min": min(row["duration_minutes"] for row in episodes if row["duration_minutes"]),
                    "mean": round(sum(row["duration_minutes"] for row in episodes if row["duration_minutes"]) / len(episodes), 2),
                    "max": max(row["duration_minutes"] for row in episodes if row["duration_minutes"])},
        "words": {"min": min(row["words"] for row in episodes),
                  "mean": round(sum(row["words"] for row in episodes) / len(episodes), 1),
                  "max": max(row["words"] for row in episodes)},
        "words_per_minute": round(sum(row["words_per_minute"] for row in episodes) / len(episodes), 1),
        "questions": sum(row["questions"] for row in episodes),
        "average_sentence_words": round(sum(row["average_sentence_words"] for row in episodes) / len(episodes), 1),
        "episodes_with_intro": sum(any(row["intro_signals"].values()) for row in episodes),
        "episodes_with_recap": sum(any(row["recap_signals"].values()) for row in episodes),
        "episodes_with_example": sum(any(row["example_signals"].values()) for row in episodes),
        "signal_totals": signal_totals,
        "repeated_8gram_share": round(total_repeat / max(1, total_tokens), 3),
        "repeated_phrases": repeated,
        "episodes_data": episodes,
        "method": "Local whisper-large-v3-turbo ASR; aggregate evidence only, not publication-grade quoting.",
    }
    (ROOT / "metrics.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# Radio Syntea audio analysis",
        "",
        "Machine transcript analysis of all 16 downloaded Computer Vision episodes. "
        "The local recogniser is useful for aggregate style, pacing and repetition; it is not an official transcript.",
        "",
        "## Aggregate",
        "",
        f"- Episodes: **{summary['episodes']}**; total audio: **{summary['total_minutes']:.1f} minutes**.",
        f"- Episode length: **{summary['minutes']['min']:.1f}–{summary['minutes']['max']:.1f} minutes**, "
        f"mean **{summary['minutes']['mean']:.1f}**.",
        f"- Words: **{summary['words']['min']}–{summary['words']['max']}**, mean **{summary['words']['mean']:.0f}**; "
        f"mean pace **{summary['words_per_minute']:.0f} words/minute**.",
        f"- Average sentence: **{summary['average_sentence_words']:.1f} words**; "
        f"**{summary['questions']}** question marks across the series.",
        f"- Explicit teaching signals: intro cues in **{summary['episodes_with_intro']}/16** episodes, "
        f"recap cues in **{summary['episodes_with_recap']}/16**, and example cues in "
        f"**{summary['episodes_with_example']}/16**.",
        f"- Conversational cue counts: **{summary['signal_totals']['conversational_cues']}** across the series "
        "(agreement, fillers, `so`, `right`, `okay`); many are pedagogically useful, but they also explain "
        "the spoken verbosity.",
        f"- Exact repeated eight-word sequence tokens: **{summary['repeated_8gram_share'] * 100:.1f}%** of the corpus.",
        "",
        "## Episode table",
        "",
        "| # | Episode | Min | Words | WPM | Questions | Avg sentence |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]
    for row in episodes:
        lines.append(
            f"| {row['episode']} | {row['title']} | {row['duration_minutes']:.1f} | "
            f"{row['words']} | {row['words_per_minute']:.0f} | {row['questions']} | "
            f"{row['average_sentence_words']:.1f} |")
    lines += [
        "",
        "## Repeated phrases",
        "",
        "| Phrase | Episodes/positions |",
        "|---|---:|",
    ]
    lines += [f"| {row['phrase']} | {row['count']} |" for row in repeated[:30]]
    lines += [
        "",
        "## Pattern found",
        "",
        "- Strong teaching shape: a concrete situation or question, definition, an example, a misconception, "
        "a recap and a closing prompt.",
        "- Conversational bridges are frequent: agreement tokens, restatement and co-host acknowledgement add "
        "warmth but often add no new content.",
        "- Episodes run 10.5–14.8 minutes (mean 12.4) and typically carry several concepts in one listening block. "
        "The material remains clear, but the recap-and-close pattern plus conversational cues makes later "
        "episodes feel longer than their teaching payload requires.",
        "- The useful improvement is not a different voice style. It is tighter structure: one central question, "
        "no more than three teaching beats, one worked example, one misconception and one recap sentence.",
        "",
        "## Writing direction adopted in Learning Hub",
        "",
        "`radio-feature` keeps the familiar two-host teaching conversation but removes greetings, repeated "
        "roadmaps and repeated summaries. Medium targets roughly 3–5 minutes and Long roughly 5–8 minutes, "
        "so an on-demand episode can be listened to twice with spacing rather than becoming one long passive sit.",
        "",
    ]
    (ROOT / "STYLE_ANALYSIS.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({key: summary[key] for key in ("episodes", "total_minutes", "minutes", "words",
                                                     "words_per_minute", "questions", "repeated_8gram_share")},
                     ensure_ascii=False))


if __name__ == "__main__":
    analyse()
