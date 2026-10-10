# Configuration examples
These files are **not certified production configuration**. `starter/project.yml` generates the prototype's settings; other examples are not automatically attached.

The camera description belongs only in a build with in-app capture; the current UI does not request camera access. There is deliberately no blanket library, microphone, location, ATT or cloud entitlement. The privacy manifest has empty arrays to demonstrate shape only; audit required-reason APIs and actual data before writing the final embedded file. A release gate blocks unaudited manifests.

The encryption key is intentionally absent. Complete Apple's actual export-compliance determination before deciding the value of `ITSAppUsesNonExemptEncryption` or documentation. No SwiftData CloudKit capability is enabled; later sync is an owner-approved change.

Replace placeholder bundle/product IDs and URLs consistently with owner-provided values. Store non-secret local build overrides in `Local.xcconfig` (ignored); signing/private credentials remain in Keychain/approved CI secrets, not this directory.
