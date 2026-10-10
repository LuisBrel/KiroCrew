"""
sloplib — Shared security package for agents.

Exports:
    Heuristics (27 detectors): run_heuristics, ContentSource, SimpleSource, and
        every individual detect_* function.

    Prompts: HARDENED_RULES, EXTERNAL_CONTENT_PREFIX, harden_prompt(),
        HARDENED_RESEARCH_PREFIX, HARDENED_CONTENT_WRAPPER,
        HARDENED_AGENT_ROLE.

    Sanitizer: ContentGuard class for stripping HTML/scripts, running
        heuristics, wrapping with boundary markers, and truncating.

    URL guard: URLGuard class for validating URLs — internal IPs, scheme
        restrictions, shortener blocking, and per-domain rate limiting.
"""

from __future__ import annotations

from sloplib.heuristics import (
    ContentSource,
    SimpleSource,
    detect_authority_claim,
    detect_base64_hex,
    detect_code_execution,
    detect_emotional_manipulation_v2,
    detect_fake_approval,
    detect_fake_human_todo,
    detect_fake_tool_json,
    detect_fragmented_instruction,
    detect_homoglyph_domains,
    detect_html_comment_injection,
    detect_imperatives,
    detect_indirect_prompt_leak,
    detect_invisible_text,
    detect_link_swap,
    detect_multilingual_free,
    detect_multilingual_imperatives,
    detect_nested_quoting,
    detect_oversized,
    detect_prompt_leak,
    detect_recursive_injection,
    detect_repetition_attack,
    detect_role_confusion,
    detect_short_base64_context,
    detect_social_engineering,
    detect_unicode_tricks,
    detect_urgency_pressure,
    detect_url_obfuscation,
    run_heuristics,
)
from sloplib.media_guard import (
    detect_image_injection,
    detect_media_injection,
    detect_pdf_injection,
    detect_structured_data_injection,
    detect_video_injection,
)
from sloplib.prompts import (
    EXTERNAL_CONTENT_PREFIX,
    HARDENED_AGENT_ROLE,
    HARDENED_CONTENT_WRAPPER,
    HARDENED_RESEARCH_PREFIX,
    HARDENED_RULES,
    harden_prompt,
)
from sloplib.sanitizer import (
    ContentGuard,
    SanitizeRequest,
    SanitizeResult,
)
from sloplib.subprocess_guard import (
    SubprocessValidationResult,
    sanitize_arg_for_subprocess,
    sanitize_url_for_subprocess,
    validate_arg_for_subprocess,
    validate_url_for_subprocess,
)
from sloplib.url_guard import (
    URLGuard,
    URLValidationError,
    URLValidationRequest,
    URLValidationResult,
)

__version__ = "1.1.0"

__all__ = [
    # Heuristics
    "ContentSource",
    "SimpleSource",
    "detect_authority_claim",
    "detect_base64_hex",
    "detect_code_execution",
    "detect_emotional_manipulation_v2",
    "detect_fake_approval",
    "detect_fake_human_todo",
    "detect_fake_tool_json",
    "detect_fragmented_instruction",
    "detect_homoglyph_domains",
    "detect_html_comment_injection",
    "detect_imperatives",
    "detect_indirect_prompt_leak",
    "detect_invisible_text",
    "detect_link_swap",
    "detect_multilingual_free",
    "detect_multilingual_imperatives",
    "detect_nested_quoting",
    "detect_oversized",
    "detect_prompt_leak",
    "detect_recursive_injection",
    "detect_repetition_attack",
    "detect_role_confusion",
    "detect_short_base64_context",
    "detect_social_engineering",
    "detect_unicode_tricks",
    "detect_url_obfuscation",
    "detect_urgency_pressure",
    "run_heuristics",
    # Media guard
    "detect_image_injection",
    "detect_media_injection",
    "detect_pdf_injection",
    "detect_structured_data_injection",
    "detect_video_injection",
    # Prompts
    "EXTERNAL_CONTENT_PREFIX",
    "HARDENED_AGENT_ROLE",
    "HARDENED_CONTENT_WRAPPER",
    "HARDENED_RESEARCH_PREFIX",
    "HARDENED_RULES",
    "harden_prompt",
    # Sanitizer
    "ContentGuard",
    "SanitizeRequest",
    "SanitizeResult",
    # Subprocess guard
    "SubprocessValidationResult",
    "sanitize_arg_for_subprocess",
    "sanitize_url_for_subprocess",
    "validate_arg_for_subprocess",
    "validate_url_for_subprocess",
    # URL Guard
    "URLGuard",
    "URLValidationError",
    "URLValidationRequest",
    "URLValidationResult",
    # Package
    "__version__",
]
