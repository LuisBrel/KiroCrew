# Repository manifest

`REPOSITORY_MANIFEST.json` records every distributable source-repository file after build/cache exclusions. The manifest excludes itself because a cryptographic self-hash is not representable without recursion. Generated Git bundle binaries are included; the raw `.git/` directory and build caches are excluded by policy.
