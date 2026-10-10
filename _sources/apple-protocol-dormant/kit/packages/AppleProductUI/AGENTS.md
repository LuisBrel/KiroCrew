# AppleProductUI Agent Guidance

Scope: semantic design foundations and native SwiftUI components.

- Public APIs express intent, not platform-neutral CSS concepts.
- All components document accessibility, Dynamic Type, motion, contrast, and platform adaptation.
- Keep Foundation token semantics testable on Linux; conditionally compile SwiftUI surfaces.
- New visual baselines require human review. Run `swift test`; run preview/device matrices when Xcode exists.
- Do not hardcode web-style component behavior across Apple platforms.
