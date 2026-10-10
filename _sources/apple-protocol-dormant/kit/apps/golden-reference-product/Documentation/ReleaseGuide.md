# Atlas Release Guide

## Preflight

1. Resolve bundle identifiers, App Groups, universal-link domains, APNs environment, and the development team in configuration—not source.
2. Validate entitlements against the target capabilities. Remove unused entitlements.
3. Run the unit, UI, localization, accessibility, privacy-manifest, StoreKit, and backend-contract test plans.
4. Exercise account creation, login, refresh, password change, deletion, offline replay, conflict resolution, upload cancellation, and deep-link restoration.
5. Inspect the archive for embedded provisioning profiles, privacy manifests, debug symbols, and forbidden files.

## Platform-dependent commands

```bash
xcodegen generate --spec project.yml
xcodebuild -project Atlas.xcodeproj -scheme Atlas -configuration Release clean archive -archivePath build/Atlas.xcarchive
xcodebuild -exportArchive -archivePath build/Atlas.xcarchive -exportOptionsPlist Configuration/ExportOptions.plist -exportPath build/export
```

These commands require macOS, Xcode, configured signing, and explicit approval. The repository does not perform TestFlight upload or App Store submission.

## Evidence checklist

- App privacy data map matches runtime collection.
- Required-reason API declarations match linked code.
- VoiceOver critical flows, keyboard navigation, Dynamic Type, RTL, Reduced Motion, and Increased Contrast are recorded.
- StoreKit local tests cover purchase, cancellation, pending, renewal, expiry, and restore.
- APNs development simulation is distinguished from production delivery.
- Staged rollout and feature-flag rollback owners are named.
- Backend schema and client compatibility checks pass before rollout.
