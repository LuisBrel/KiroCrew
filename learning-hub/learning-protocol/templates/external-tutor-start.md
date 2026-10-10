# External tutor start prompt

Generate this prompt from live state instead of filling it manually:

```bash
python scripts/tutor_handoff.py --workspace <workspace> start-prompt \
  --program german-a1-b2 --output <workspace>/sessions/next-tutor-prompt.md
```

The prompt supplies the exact next action, active topics, due reviews, active
misconceptions, roadmap version, allowed topic IDs, evidence rules, and the
required close-session report schema.
