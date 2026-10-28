"""Portability guard: no machine-specific path may reappear in this checkout.

A file that names one user's home, a Desktop/Documents/Pictures/Downloads
location or a macOS temp folder works on one machine only. Resolve from the
file's own location, the app install folder, an environment variable or
config instead, and write `~` or a named placeholder in docs.

What is NOT scanned, and why, is listed in EXCLUDED and ALLOWED below: sealed
trees, vendored upstream text, dated records, and other owners' files whose
fix is a Shared edit. Each ALLOWED entry names the exact text it permits, so a
new machine path in the same file still fails. Offline; reads files only.
"""
from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()

# Placeholder names that stand for "some user" in fixtures and examples.
_PLACEHOLDER = r"(?:someone|you|fixture|local|example|user|name|Shared)\b"
PATTERNS = (
    ("user home", re.compile(r"/Users/(?!" + _PLACEHOLDER + r")[A-Za-z][\w.-]*")),
    ("linux home", re.compile(r"/home/(?!" + _PLACEHOLDER + r")[a-z][\w.-]*")),
    ("windows home", re.compile(r"\b[A-Za-z]:\\{1,2}Users\\{1,2}(?!" + _PLACEHOLDER + r")[\w.-]+", re.I)),
    ("home folder", re.compile(r"(?:~|\$HOME|\$\{HOME\})/(?:Desktop|Pictures|Documents|Downloads)\b")),
    ("macOS temp", re.compile(r"/private/(?:tmp|var/folders)\b")),
)

# Path prefixes never scanned (relative to the checkout root, POSIX form).
EXCLUDED = (
    # Sealed trees: read-only for every round (their MANIFESTs pin bytes).
    "learning-hub/learning-protocol/",
    "learning-hub/skills/study-pack/",
    "learning-hub/skills/learning-protocol/",
    "personal-crew/personal-protocol/",
    # Owned by the LinkedIn / vendor worker.
    "personal-crew/vendor-skills/",
    # Generated test and validation output: dated records of one run.
    "research-studio/reports/",
    "_sources/apple-protocol-dormant/kit/docs/reports/",
    "learning-hub/data/",
    # Preserved app state and app-managed dependency trees are runtime data,
    # not installable source. They can contain third-party metadata verbatim.
    "personal-crew/data/",
    ".build/sessions/",
    ".build/worktrees/",
    # Install/update rollback snapshots are generated recovery data and may
    # preserve the machine-specific paths that were present at backup time.
    ".build/backups/",
    # Virtualenvs, browser profiles and other generated scratch under the
    # owning checkout are reproducible test output, not source.
    ".build/tmp/",
    # Reproducible release bundles are generated and ignored. They preserve the
    # source tree's historical machine-path records but are not canonical source.
    ".build/releases/",
    # Model-bakeoff and image-test scratch: logs and one-off runners, git-ignored, never
    # shipped. They print the model directories they ran from, which is the point of a log.
    ".build/bakeoff/",
    ".build/image-test/",
    ".build/image-sweep/",
)
# Any path segment that marks vendored third-party text.
EXCLUDED_SEGMENTS = ("github-public-skills", "node_modules", ".venv", ".venv-tests312", "__pycache__", ".git")

# file -> exact text the file may carry; anything else matching PATTERNS fails.
ALLOWED = {
    # Dated records: historical evidence of where something ran.
    "docs/archive/candidate-apps.md": ("~/Desktop/agents", "~/Desktop/CONTENT_PIPELINE_MASTER_PLAN.md"),
    "docs/archive/LOCAL_TEST_RUNS_2026-09-28_journal.md": ("~/Desktop/agents",),
    "docs/archive/SINGLE_VENTURE_LOCAL_HANDOFF.md": ("/Users/luisbrel/kirocrew-build",),
    "agentic-voice-crew-bridge/docs/LIVE_ACCEPTANCE-2026-09-13.md": ("/Users/luisbrel/Desktop/agents/agentic_voice",),
    "pipeline-studio/README.md": ("/private/tmp/pipeline-studio-src",),
    # The macOS /tmp -> /private/tmp alias, normalised before a containment check.
    "apple-engineering-control/library/scripts/kitlib.py": ("'/private/tmp'",),
    "_sources/apple-protocol-dormant/kit/app-kit/scripts/kitlib.py": ("'/private/tmp'",),
    "learning-hub/prepare_install.py": ("/tmp -> /private/tmp",),
    # Dated validation records: the walkthrough directory those runs were made in.
    "learning-hub/CHANGELOG.md": ("~/Desktop/lh-walkthrough/",),
    "learning-hub/docs/MEDIA_WRITING_RULES.md": ("~/Desktop/lh-walkthrough/",),
    "learning-hub/docs/MODEL_OPTIONS_AUDIO.md": ("~/Desktop/lh-walkthrough/",),
    # Negative mentions: the text says this path is NOT read any more.
    "personal-crew/lib/agent-core/README.md": ("~/Desktop/STUDIO_CREDENTIALS/credentials.env",),
    "personal-crew/lib/agent-core/core/config.py": ("~/Desktop/STUDIO_CREDENTIALS/credentials.env",),
    "personal-crew/lib/agent-core/core/credentials.py": ("~/Desktop/STUDIO_CREDENTIALS/credentials.env",),
    "personal-crew/tests/test_moved_crons.py": ('"$HOME/Desktop"',),
    # Spec text describing macOS folder permissions, not a path the code uses.
    "docs/kirocrew-specs/desktop-app.md": ("`~/Downloads`", "`~/Documents`", "`~/Desktop`", "`~/Pictures`"),
    # The bundled engine's own machine-path guard patterns, not paths the code uses.
    "pipeline-studio/engine/tools/repo_doctor.py": (r"~/Desktop(?:/|\\b)",),
    "pipeline-studio/engine/tools/build_release.py": (r"~/Desktop(?:/|\b)",),
}

# Path prefix -> exact texts the files under it may carry, and paths under those texts.
# Unlike ALLOWED, only the listed text is removed before the check, so any other machine
# path in the same file, or on the same line, still fails.
ALLOWED_UNDER = {
    # Bundled engine repository; canonical root checked on every helper call; engine unchanged at e84f421.
    "pipeline-studio/engine/": (
        "/Users/luisbrel/Desktop/_CONTENT/video-pipeline",
        "~/Desktop/_CONTENT/video-pipeline",
    ),
}

# Engine files that may carry machine paths: dated engine records, evidence and test fixtures;
# historical Mac paths, not runtime config; engine pinned at e84f421. Exact paths only, so any
# other engine file - code, configs, workflows, scripts, or a NEW file, docs ones included -
# stays strict.
ALLOWED_FILES = frozenset({
    "pipeline-studio/engine/README_LOCAL.md",
    "pipeline-studio/engine/content_pipelines/video/README.md",
    "pipeline-studio/engine/docs/ANIMATION_TECHNOLOGY_DECISION_2026-08-25.md",
    "pipeline-studio/engine/docs/COMFYUI_DIRECT_RUNTIME_RECOVERY_2026-08-27.md",
    "pipeline-studio/engine/docs/COMFYUI_WORKFLOW_AUDIT_2026-08-24.md",
    "pipeline-studio/engine/docs/DEPLOYMENT_STATUS.md",
    "pipeline-studio/engine/docs/DUBBING_RUNBOOK.md",
    "pipeline-studio/engine/docs/EXACT_AV_HUMAN_REVIEW_HANDOFF.md",
    "pipeline-studio/engine/docs/FULL_LOAD_TEST_2026-09-29.md",
    "pipeline-studio/engine/docs/HOSTED_VIDEO_WORKFLOW.md",
    "pipeline-studio/engine/docs/LAST_LANTERN_LOCAL_VOICE_ROUTE.md",
    "pipeline-studio/engine/docs/MINIMAX_H3_COHERENT_SCENE_2026-09-28.md",
    "pipeline-studio/engine/docs/MINIMAX_H3_FAST_VARIANTS_2026-09-27.md",
    "pipeline-studio/engine/docs/MINIMAX_H3_SCENE_V2_2026-09-28.md",
    "pipeline-studio/engine/docs/MINIMAX_H3_SHORTS_2026-09-29.md",
    "pipeline-studio/engine/docs/MODEL_FIRST_STATION_WORKFLOW.md",
    "pipeline-studio/engine/docs/MODEL_PROFILE_SOURCES.md",
    "pipeline-studio/engine/docs/MODEL_READINESS_2026-07-26.md",
    "pipeline-studio/engine/docs/PARALLEL_SESSIONS.md",
    "pipeline-studio/engine/docs/QWEN_IMAGE_21.md",
    "pipeline-studio/engine/docs/REPOSITORY_STORAGE_RETENTION.md",
    "pipeline-studio/engine/docs/STORYBOOK_ROOFTOP_V30_CANDIDATE.md",
    "pipeline-studio/engine/docs/STUDIO_INSTALLED_HOST.md",
    "pipeline-studio/engine/docs/TWO_SPEAKER_DIALOGUE_CANARY_V4.md",
    "pipeline-studio/engine/docs/TWO_SPEAKER_DIALOGUE_CANARY_V5.md",
    "pipeline-studio/engine/docs/TWO_SPEAKER_DIALOGUE_CANARY_V6.md",
    "pipeline-studio/engine/docs/UPGRADE_RECOVERY_TRIAL.md",
    "pipeline-studio/engine/docs/WAN22_I2V_DIAGNOSTIC_RUNBOOK.md",
    "pipeline-studio/engine/docs/WAN22_RUNTIME_REPAIR.md",
    "pipeline-studio/engine/docs/YOUTUBE_STUDIO_EXPANDED_GOAL.md",
    "pipeline-studio/engine/docs/evidence/episode_node_retakes_and_contact_2026-09-07.json",
    "pipeline-studio/engine/docs/evidence/full_load_test_2026-09-29.json",
    "pipeline-studio/engine/docs/evidence/image_engineer_and_optin_retirement_2026-09-27.json",
    "pipeline-studio/engine/docs/evidence/image_engineer_bridge_runtime_canary_2026-08-27T054003Z.json",
    "pipeline-studio/engine/docs/evidence/image_engineer_independent_audit_2026-08-27_v2.json",
    "pipeline-studio/engine/docs/evidence/image_engineer_runtime_canary_2026-08-27.json",
    "pipeline-studio/engine/docs/evidence/ltx25-mlx-link-repair-20260829.json",
    "pipeline-studio/engine/docs/evidence/ltx_25_mlx_runtime_attempt_2026-09-27.json",
    "pipeline-studio/engine/docs/evidence/minimax_h3_coherent_scene_2026-09-28.json",
    "pipeline-studio/engine/docs/evidence/minimax_h3_content_sweep_2026-09-28.json",
    "pipeline-studio/engine/docs/evidence/minimax_h3_fast_variant_scan_2026-09-27.json",
    "pipeline-studio/engine/docs/evidence/minimax_h3_i2v_turbo_canary_2026-09-28.json",
    "pipeline-studio/engine/docs/evidence/minimax_h3_length_tiers_2026-09-29.json",
    "pipeline-studio/engine/docs/evidence/minimax_h3_scene_v2_2026-09-28.json",
    "pipeline-studio/engine/docs/evidence/minimax_h3_shorts_2026-09-29.json",
    "pipeline-studio/engine/docs/evidence/phase_f_t025_independent_audit_2026-08-30_v4.json",
    "pipeline-studio/engine/docs/evidence/pobruno_blender_agent_local_audit_2026-08-28.json",
    "pipeline-studio/engine/docs/evidence/qwen_image_2.1_edit_and_2511_removal_2026-09-21.json",
    "pipeline-studio/engine/docs/evidence/qwen_image_2.1_install_2026-09-21.json",
    "pipeline-studio/engine/docs/evidence/rebuild_execution_2026-09-05.json",
    "pipeline-studio/engine/docs/evidence/storage_cleanup_2026-09-01.json",
    "pipeline-studio/engine/docs/evidence/two_speaker_v5_independent_machine_audit_2026-08-30.json",
    "pipeline-studio/engine/docs/evidence/two_speaker_v6_independent_visual_rejection_2026-08-30.json",
    "pipeline-studio/engine/docs/evidence/wan22_native_official_lightx2v_workflow_install_2026-08-28.json",
    "pipeline-studio/engine/docs/evidence/wan22_native_official_lightx2v_workflow_install_v2_2026-08-28.json",
    "pipeline-studio/engine/docs/evidence/wan22_native_official_lightx2v_workflow_install_v3_2026-08-28.json",
    "pipeline-studio/engine/docs/evidence/wan22_official_lightx2v_lora_intake_2026-08-28.json",
    "pipeline-studio/engine/docs/evidence/wan22_text_conditioning_compare_2026-08-28.json",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v3.json",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v4.json",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v5.json",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v6.json",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v7.json",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v8.json",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v9/junit.xml",
    "pipeline-studio/engine/docs/evidence/youtube_studio_verification_2026-08-30_v9/pytest-output.txt",
    "pipeline-studio/engine/docs/evidence/z_image_retirement_followup_2026-09-27.json",
    "pipeline-studio/engine/docs/evidence/z_image_turbo_removal_2026-09-27.json",
    "pipeline-studio/engine/kiro_apps/docs/candidate-apps.md",
    "pipeline-studio/engine/kiro_apps/docs/kirocrew-specs/desktop-app.md",
    "pipeline-studio/engine/tests/test_braille_card_plan.py",
    "pipeline-studio/engine/tests/test_build_release.py",
    "pipeline-studio/engine/tests/test_delivery_loudness_and_caption_font.py",
    "pipeline-studio/engine/tests/test_pytest_evidence_plugin.py",
    "pipeline-studio/engine/tests/test_report_media_containment.py",
    "pipeline-studio/engine/tests/test_resource_registry.py",
    "pipeline-studio/engine/tests/test_studio_batch.py",
    "pipeline-studio/engine/tests/test_studio_media_library.py",
    "pipeline-studio/engine/tests/test_studio_node_progress.py",
    "pipeline-studio/engine/tests/test_studio_storyboard_actions.py",
    "pipeline-studio/engine/tests/test_two_speaker_dialogue_canary_v2.py",
    "pipeline-studio/engine/tests/test_two_speaker_dialogue_canary_v3.py",
})

BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".docx", ".xlsx", ".zip", ".mp4",
                   ".mp3", ".wav", ".ico", ".icns", ".woff", ".woff2", ".ttf", ".otf", ".sqlite", ".db",
                   ".pyc", ".gz", ".tar", ".dylib", ".so", ".dll", ".exe"}


def scanned_files(root: Path = ROOT):
    for path in root.rglob("*"):
        if not path.is_file() or path.resolve() == SELF or path.suffix.lower() in BINARY_SUFFIXES:
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith(EXCLUDED) or set(path.relative_to(root).parts) & set(EXCLUDED_SEGMENTS):
            continue
        name = path.name
        if name.startswith("MANIFEST") or name.startswith("resource-provenance"):
            continue
        yield rel, path


def offenders():
    found = []
    for rel, path in scanned_files():
        if rel in ALLOWED_FILES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        allowed = ALLOWED.get(rel, ())
        scoped = [re.compile(re.escape(token) + r"(?![\w.-]|/\.\.)")
                  for prefix, tokens in ALLOWED_UNDER.items() if rel.startswith(prefix) for token in tokens]
        for number, line in enumerate(text.splitlines(), 1):
            checked = line
            for rx_token in scoped:
                checked = rx_token.sub("", checked)
            for label, rx in PATTERNS:
                if rx.search(checked) and not any(token in line for token in allowed):
                    found.append(f"{rel}:{number}: {label}: {line.strip()[:160]}")
                    break
    return found


class NoMachinePaths(unittest.TestCase):
    def test_preserved_app_data_is_not_scanned_as_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data_file = root / "personal-crew" / "data" / ".deps" / "runtime.json"
            source_file = root / "personal-crew" / "source.py"
            data_file.parent.mkdir(parents=True)
            data_file.write_text('{"builder": "/Users/runner/work"}', encoding="utf-8")
            source_file.write_text("PORTABLE = True\n", encoding="utf-8")
            scanned = {rel for rel, _ in scanned_files(root)}
        self.assertNotIn("personal-crew/data/.deps/runtime.json", scanned)
        self.assertIn("personal-crew/source.py", scanned)

    def test_no_machine_specific_paths(self):
        found = offenders()
        self.assertEqual(found, [], "machine-specific paths:\n" + "\n".join(found))

    def test_allow_list_has_no_stale_entries(self):
        # An ALLOWED file that no longer carries its text should leave the list.
        stale = []
        engine_missing = not (ROOT / "pipeline-studio" / "engine").exists()
        for rel, tokens in ALLOWED.items():
            path = ROOT / rel
            if not path.is_file():
                # The bundled engine is a foreign, git-ignored checkout. A fresh
                # worktree legitimately lacks it; if the engine is present, its
                # itemised allowances remain strict.
                if engine_missing and rel.startswith("pipeline-studio/engine/"):
                    continue
                stale.append(f"{rel}: missing")
                continue
            text = path.read_text(encoding="utf-8")
            stale += [f"{rel}: {token!r} absent" for token in tokens if token not in text]
        self.assertEqual(stale, [], "\n".join(stale))

    def test_the_guard_catches_a_machine_path(self):
        samples = ("/Users/alice/Desktop/x", "C:\\Users\\alice\\x", "~/Desktop/kirocrew_apps", "/private/tmp/x")
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertTrue(any(rx.search(sample) for _, rx in PATTERNS))
        for placeholder in ("/Users/someone/x", "/home/you/.aws", "~/.kiro/crew"):
            with self.subTest(placeholder=placeholder):
                self.assertFalse(any(rx.search(placeholder) for _, rx in PATTERNS))


if __name__ == "__main__":
    unittest.main()
