# <Procedure name>: setup checklist

Stages: <N> · Works on Windows, macOS and Linux; where a step differs, all three
are shown.

## Before you start

- [ ] You can sign in to: <accounts and roles needed>
- [ ] Your destination tools are open: <password manager / CI provider secret
      settings / hosting platform settings / local secret store>
- Secret values never go into this file, a chat, a shared terminal log, or a file an
  agent writes. Type or paste each one only into the destination named in its stage.

---

## Stage 1/<N> · <Name>

Goal: <one sentence>

1. Open <URL>.
2. <Click> → <click> → <click>.
3. Copy <value name> (<secret | public>).
4. Put it in <destination>, under the key `<KEY_NAME>`:
   - Web UI: <screen and field>
   - Windows: <only if the step differs; a command that prompts for the value>
   - macOS: <same>
   - Linux: <same>

> **Stop:** <irreversible action>. Continue only if <condition you can check>.

- [ ] Done when: <observable result, for example "`<KEY_NAME>` is listed in the
      destination's settings">

---

<!-- Repeat one "Stage n/N" section per step, in dependency order. -->

## Summary

| Key | Secret | Destination | Done |
|---|---|---|---|
| `<KEY_NAME>` | <yes / no> | <destination> | [ ] |

Still to do by hand:

- <anything that could not be done in a stage, or "nothing">
