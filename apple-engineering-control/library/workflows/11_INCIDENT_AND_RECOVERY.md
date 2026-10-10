# Support, monitor and recover without destroying evidence


**Load:** `support-operations`, `apple-security-review`, `backup-restore`, `storekit-commerce`, `appstore-release`.

1. Classify incident: data loss, privacy/security, purchase failure, crash, report corruption or general support. Record affected versions, devices, first seen time and minimal redacted reproduction. Do not ask for full customer databases by default.
2. Preserve originals and logs with access/retention controls. Do not auto-delete stores, reset all user defaults, erase devices or reinstall before collecting the evidence needed for recovery.
3. Stop hazardous behavior first: disable a risky optional service only through a reviewed mechanism; preserve existing exports/access. Store rollback may require a new binary, so do not promise an instant app downgrade.
4. For local data, restore copies into a separate test location and validate integrity before advising customers. For hosted services, use reviewed incident and breach-response/legal procedures; mandatory notifications depend on facts/jurisdiction.
5. Reproduce, write regression tests, use the bounded engineering loop, and independently review a fix. Do not rush unsupported restore promises or bypass StoreKit verification to hide a purchase bug.
6. Communicate factual status, workaround limitations and safe instructions through the support channel. Obtain customer permission before accessing sensitive content.
7. After resolution, add cause, detection gap, corrective actions and prevention tests. Update skills/workflows only where reusable; retain detailed incident evidence outside broad agent context with least-privilege access.

**Output:** incident record, safe workaround/fix, validation and follow-up controls. **Stop:** data destruction, unverified breach claims, unauthorized remote action or disclosure of customer information. No monitoring service is actually running until configured by the owner.
