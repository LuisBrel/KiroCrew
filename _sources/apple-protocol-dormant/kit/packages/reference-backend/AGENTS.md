# Reference Backend Package Guide

Keep `ReferenceBackendCore` portable and testable without network or database credentials. The executable socket adapter is intentionally small; route, policy, and persistence logic belong behind typed boundaries. Do not add shell-assembled commands, unbounded request bodies, plaintext password storage, bearer-token logging, or automatic destructive migrations. Run `swift test`; for Docker-backed changes also run the documented Compose profile and record when it was unavailable.
