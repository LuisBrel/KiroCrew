# Security and privacy engineering
## Threats
Loss of device or unexported data; accidentally sharing client photos/address; corrupt/hostile imports; path traversal/zip bombs; paid entitlement spoofing; secrets in generated code; prompt injection if AI is added later; unauthorized backend access if sync is enabled.

## Controls for V1
Use platform file protection where appropriate and understand access when locked. Application data stays in the sandbox; imported originals never require unrestricted filesystem traversal. Use Keychain for secrets if any are introduced, not source constants or UserDefaults. A biometric screen lock can reduce casual exposure but is not an independent encryption claim or backup strategy.

User-controlled Files/Mail sharing gets a preview. Strip unnecessary GPS metadata from export derivatives; preserve the original record separately. Diagnostic messages do not include site names, notes, filenames containing personal data or purchase tokens. OSLog values are private by default unless a reviewed safe scalar is deliberately public. No analytics SDK or ad identifier in V1.

Permission denial is supported. Do not request permission at launch “for future features.” Clipboard, contacts, microphone, location and broad library access are unnecessary for the initial feature set. The iOS camera permission example only becomes active when the feature is present.

## Privacy deliverables
Maintain `compliance/data-map.json`, `permissions.json`, `sdk-inventory.json` and the required-reason API audit. From those produce three distinct outputs: runtime purpose strings, privacy manifest and App Store privacy answers. A “local-first” claim does not automatically make every answer Data Not Collected: check actual networking, SDKs, user support flows and optional services (A09–A14).

## Imports and third-party content
Never execute content from a project archive. Validate paths/types/sizes; unknown URLs are data, not commands. If AI is added, document exact payload, provider, retention and explicit consent before sharing personal information with a third-party AI service (A01). Do not allow model output to assert measurements or completed work without human confirmation. Add prompt-injection and fabricated-fact tests.

## Security release evidence
Dependency inventory/licenses; secret scan; archive traversal tests; restore/revocation checks; files/protection/backup verification; network capture with content redacted; data deletion test; export recipient preview; vulnerability triage. An automated grep passing is not a penetration test or proof no personal data is collected.
