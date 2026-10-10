# macOS distribution — later phase
Sources A01, A26–A28. This kit's V1 is an iOS/iPadOS product. A Mac Studio can build it; that does not create a native Mac target automatically.

## Mac App Store
Plan a genuinely usable desktop workflow and test all advertised Mac interactions. Store distribution requires its review/capability/payment rules and App Sandbox. Use system file selection and security-scoped access where applicable, not broad disk access assumptions. Investigate printing, window management, keyboard commands, menus, drag/drop and file document behavior. Keep app self-contained and use the store's appropriate update/distribution mechanism.

## Direct distribution
For a separate direct Mac app, use the owner's Developer ID certificate, hardened runtime with justified entitlements, correct nested-code signing, notarization and stapling. Apple notarization is an automated security check, not full App Store editorial review or a guarantee the app is safe. Design secure updates, license handling, payment/tax/customer support separately. No certificate or checkout service is supplied here.

Owner-run validation examples, after preparing the actual signed artifact:
```sh
codesign --verify --deep --strict --verbose=2 /path/to/FieldBrief.app
spctl --assess --type execute --verbose=4 /path/to/FieldBrief.app
xcrun notarytool submit /path/to/FieldBrief.zip --keychain-profile YOUR_PROFILE --wait
xcrun stapler staple /path/to/FieldBrief.app
xcrun stapler validate /path/to/FieldBrief.app
```
These are not an automatic signing recipe: sign nested code intentionally before verification, choose the correct distributable/installer workflow and verify Apple's current documentation. Do not use the obsolete notarization `altool` flow. Credentials belong in an owner-managed Keychain profile, not command history or committed files.

## Product boundary
Do not require customers' iPhones to connect to the developer's Mac Studio. A later optional personal Mac model/sync feature needs pairing security, network permissions, offline fallback and review instructions; it must not replace the independently useful mobile workflow without clear product decisions.
