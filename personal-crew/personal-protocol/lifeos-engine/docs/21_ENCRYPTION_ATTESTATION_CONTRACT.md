# Encryption Attestation Contract

A command-line flag is not evidence of encryption. LifeOS therefore refuses to unlock sensitive/restricted canonical writes merely because an operator selects `encrypted_volume` or `sqlcipher`.

An encrypted profile now requires a non-secret JSON attestation that:

- names the selected profile and concrete mechanism;
- records who or what verified it;
- has verification and expiry times;
- is bound to the SHA-256 fingerprint of the resolved runtime-state path;
- contains a non-secret evidence or ticket reference;
- explicitly states that it contains no secrets;
- has no unknown fields.

The attestation is an auditable deployment assertion, not the encryption implementation. Production deployment still has to supply and validate the real encrypted volume or SQLCipher-compatible backend. Expired, mismatched, future-dated, secret-bearing, or differently bound attestations fail closed.

```bash
python tools/lifeos_local.py \
  --security-profile encrypted_volume \
  --encryption-attestation /secure/config/lifeos-encryption-attestation.json \
  journal "restricted entry" --persist --privacy sealed
```
