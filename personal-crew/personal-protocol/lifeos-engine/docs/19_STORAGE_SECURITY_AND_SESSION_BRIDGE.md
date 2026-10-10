# Storage Security and Session-to-Luis-B Bridge

## At-rest profiles

LifeOS now distinguishes three deployment declarations:

| Profile | Meaning |
|---|---|
| `development_plaintext` | Plain SQLite plus filesystem permissions; sensitive/restricted writes denied by default |
| `encrypted_volume` | Operator asserts that the runtime directory resides on an encrypted volume |
| `sqlcipher` | Database backend is expected to enforce SQLCipher-compatible encryption |

The profile is a policy input. Declaring a profile does not itself encrypt data; deployment validation must verify the actual environment before production use.

`SecureStoreGateway` blocks `sensitive`, `restricted`, and `sealed` canonical writes under the plaintext profile. Public, ordinary, and private development data remain available for implementation and testing.

## Session bridge

`SessionEvidenceBridge` composes the ephemeral session guard with the canonical evidence service:

```text
raw turn (memory only)
  → explicit excerpt selection
  → optional selected-excerpt sink
  → separate explicit identity-promotion approval
  → personal evidence
  → Luis-B Curator proposal/update
```

Assistant/tool/system text remains model-tainted and cannot cross the bridge as direct user evidence.

## Recommended local CLI

```bash
python tools/lifeos_local.py init
python tools/lifeos_local.py doctor
python tools/lifeos_local.py journal "thought"                 # ephemeral
python tools/lifeos_local.py journal "entry" --persist         # explicit persistence
python tools/lifeos_local.py integrity
```

Runtime state defaults outside the package. A sealed journal entry is rejected on the default plaintext profile.
