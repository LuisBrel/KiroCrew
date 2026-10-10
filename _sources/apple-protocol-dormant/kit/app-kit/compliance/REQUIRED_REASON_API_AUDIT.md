# Required-reason API audit worksheet
Sources A10–A12 and A36. This is not complete for the final app.

Inspect app and transitive SDK usage of Apple's current required-reason categories. File timestamps, disk capacity, UserDefaults and other covered APIs can appear during seemingly ordinary storage/performance work. Match each API call to its actual permitted purpose and required declaration. Do not invent a reason or copy a universal manifest.

| API/category | File/symbol | Real purpose | Apple-approved reason | App/SDK manifest | Test/privacy impact |
|---|---|---|---|---|---|
| [inventory needed] | | | [verify current source] | | |

The supplied `PrivacyInfo.example.xcprivacy` intentionally has empty arrays because it is an example, not a completed audit. It is not automatically attached to the starter target. Final release is blocked until reviewed. If adding private-app UserDefaults, CA92.1 is a reference to investigate (A36), not blanket permission for unrelated accesses. Privacy manifests do not replace App Privacy labels or runtime purpose strings.
