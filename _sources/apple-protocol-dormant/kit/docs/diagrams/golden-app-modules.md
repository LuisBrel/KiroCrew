# Golden App Modules

```mermaid
graph TD
  Targets[iOS/iPad/macOS/watch/widget/intents/vision] --> Feature[Atlas feature state]
  Feature --> Core[AppleProductCore]
  Feature --> UI[AppleProductUI]
  Core --> Domain[Domain models]
  Core --> Net[Networking boundary]
  Core --> Offline[Offline queue/conflicts]
  Core --> Secure[Token store]
  Net --> API[OpenAPI reference backend]
```
