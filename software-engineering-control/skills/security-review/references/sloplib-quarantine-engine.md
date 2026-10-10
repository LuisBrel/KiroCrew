# Security engines behind security-review

Division of labor: security-review owns the *standards* — local
threat-focused review, mandatory reachability/evidence/impact/remediation/
verification on every finding. Our engines supply *detection* and *context*:

- **agent-core quarantine** (Personal Crew `lib/agent-core/quarantine/`) — SI-1
  card model: `card.py` (QuarantineCard), `heuristics.py` (`SimpleSource`,
  `run_heuristics`), `store.py` (persistence), `renderer.py` (card rendering).
  Used to gate any untrusted input a finding depends on (email, web search
  result, imported content).
- **sloplib** (Personal Crew `lib/sloplib/sloplib/`) — prompt-injection and social-
  engineering detectors: `detect_imperatives`, `detect_fake_tool_json`,
  `detect_fake_approval`, `detect_fake_human_todo`, `detect_base64_hex`,
  `detect_link_swap`, `detect_homoglyph_domains`, `detect_oversized`,
  `detect_html_comment_injection`, `detect_nested_quoting`,
  `detect_role_confusion`, `detect_authority_claim`, `detect_urgency_pressure`,
  `detect_code_execution`, `detect_social_engineering`, `detect_url_obfuscation`,
  `detect_prompt_leak`. Plus `sanitizer.py`, `url_guard.py`,
  `subprocess_guard.py`, `media_guard.py`.
- **audit-rca discipline** (formerly `workflows/audit-rca.js`, retired 2026-09-28) — adversarial
  verification discipline: enumerate a defect class, adversarially verify each
  finding truly ships/manifests, rank; or root-cause a single bug to a
  definitive chain.

## Adapter rung ladder

- **Rung 1 — sloplib + quarantine loaded.** Run sloplib detectors over any
  untrusted content in scope before treating it as evidence:

  ```sh
  cd ~/.kiro/crew/apps/personal-crew/lib/sloplib && python -c "
  from sloplib.heuristics import SimpleSource, run_heuristics
  from sloplib.heuristics import detect_fake_approval, detect_prompt_leak
  src = SimpleSource(text='<content-under-review>')
  print(run_heuristics(src))            # -> set of flags
  print(detect_fake_approval(src.text))
  "
  ```

  Quarantine cards (`lib/agent-core/quarantine/card.py`) document why input was
  flagged; reference the card in the finding's evidence, don't restate the raw
  payload.
- **Rung 2 — adversarial audit/root-cause.** For sweep/root-cause work, apply
  the `audit-rca` discipline (formerly `workflows/audit-rca.js`) first, then map its ranked output into the
  desk's finding schema (reachability → evidence → impact → remediation →
  verification). The workflow's adversarial-verify phase satisfies the desk's
  "truly manifests" gate.
- **Rung 3 — Static/manual.** Review the surface statically; findings are
  hypothesis-grade and clearly marked unverified.
- **Rung 4 — Escalate.** Produce the numbered verification script for the user
  to run (e.g. repro steps, env inspection) and await output.

## Wiring commands

- sloplib self-test: `cd ~/.kiro/crew/apps/personal-crew/lib/sloplib && python -m pytest -q`
- agent-core self-test: `cd ~/.kiro/crew/apps/personal-crew/lib/agent-core && PYTHONPATH=.:../sloplib python3 -m pytest tests -q`
- Both engines import from Personal Crew `lib/agent-core` + `lib/sloplib` on the path;
  no separate legacy service virtualenv exists anymore.

## Failure modes

- **Raw payload pasted into a report.** Never paste untrusted content
  verbatim into findings — render it through `renderer.py` or quote only the
  minimal flagged span; otherwise the report becomes a re-injection vector.
- **Heuristic false positive.** A detector flag is a *tripwire*, not a
  conviction: verify reachability and impact before writing the finding.
- **Reviewing instead of fixing.** security-review is read-only; the
  remediation text is guidance for the fix path (the `audit-rca` discipline is
  map-don't-fix too). Any code change goes through code-quality/build-feature.
