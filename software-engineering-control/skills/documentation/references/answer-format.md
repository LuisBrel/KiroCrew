# Answer and evidence format

## Human answer

1. Package, resolved version, and basis.
2. Direct answer.
3. Minimal code or configuration.
4. Version-specific notes and prerequisites.
5. Limitations or unresolved evidence.
6. Sources with IDs and URLs.

Use adjacent citations such as `[D1]`. Do not cite one source after several
unrelated paragraphs.

## Good answer

> Package `example-sdk`, resolved 4.2.1 from `package-lock.json`.
>
> Set `timeout_ms` on construction; it accepts an integer in milliseconds in
> 4.2 [D1].
>
> ```python
> client = Client(timeout_ms=5_000)
> ```
>
> The `timeout` alias appears in 4.3 and will fail on 4.2 [D2].

## Bad answer

> Install the newest package and use `timeout=5`.

It changes the environment without permission, ignores the pinned version, and
does not cite the API.

## Evidence ledger

Use `assets/templates/docs-evidence.json`. Source version may be the resolved
major/minor, exact version, or `all` only when the document genuinely applies
across versions. Every claim must cite at least one official source compatible
with the resolved major/minor version. If `version_basis` is `manifest`, fill
`version_caveat` and repeat that limitation in the human answer; a declaration
does not prove the installed runtime version.
