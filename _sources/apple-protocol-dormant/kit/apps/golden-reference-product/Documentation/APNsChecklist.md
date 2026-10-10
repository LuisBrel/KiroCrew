# APNs Configuration Checklist

- Use environment-specific bundle identifiers, topics, keys, and backend endpoints.
- Keep APNs keys out of the repository and device logs.
- Treat device tokens as mutable; send updates to the backend idempotently.
- Handle denied, provisional, authorized, and later-revoked states.
- Validate payload size, category registration, interruption level, and sensitive-data minimization.
- Test a local simulated notification path separately from real APNs delivery.
