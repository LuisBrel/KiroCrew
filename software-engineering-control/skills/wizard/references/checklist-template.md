# Checklist: <job name>

Stages: <N>. Where Windows, macOS and Linux differ, a stage shows all three.

## First

- [ ] Accounts you need, with the right role: <list>
- [ ] Have these open: <password manager, CI secret settings, hosting settings, local secret store>
- Paste each secret only into the place its stage names. Never paste one here, in
  a chat, in a shared terminal log, or into a file an agent writes.

---

## <n>/<N> · <stage name>

Aim: <one sentence>

1. Go to <URL>.
2. Click <menu> → <page> → <button>.
3. Copy <value> (<secret | public>).
4. Save it to <destination> under `<KEY_NAME>`:
   - In the browser: <page and field>
   - Windows / macOS / Linux: <only when they differ: a command that prompts for the value>

> **Stop here:** <the step that cannot be undone>. Carry on only when <a check you can see>.

- [ ] Finished when: <what you see, for instance "`<KEY_NAME>` shows in the destination's settings">

---

<!-- Add one numbered stage section per step, ordered by what each one needs first. -->

## All keys

| Key | Secret? | Where it goes | Done |
|---|---|---|---|
| `<KEY_NAME>` | <yes / no> | <destination> | [ ] |

Still manual: <anything no stage covered, or "nothing">
