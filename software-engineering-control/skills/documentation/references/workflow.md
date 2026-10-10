# Documentation answer workflow

## 1. Parse the question

Identify the requested operation, package, environment, and whether the answer
depends on a default, version, platform, or optional feature.

## 2. Resolve identity and version

Follow `version-resolution.md`. If evidence conflicts, do not choose silently.
State each version and ask which environment is authoritative when that affects
the answer.

## 3. Retrieve narrowly

Retrieve only the sections needed for:

- API signature and return behavior;
- configuration/defaults;
- prerequisites and platform limits;
- version change or deprecation; and
- error semantics relevant to the question.

Record each source in the ledger as it is opened.

## 4. Build the smallest correct answer

Prefer a minimal complete example over a broad tutorial. Explain only
non-obvious behavior. Cite every version-sensitive assertion and code
assumption.

For debugging:

1. Map the observed error to documented behavior.
2. Separate documented causes from hypotheses.
3. Give a read-only diagnostic before any change.
4. Propose the smallest reversible change.

## 5. Validate

Run `scripts/validate_docs.py`. A failed gate means the answer is provisional,
not "probably correct."

## Worked comparison

Good:

> Package `example-sdk`, resolved 4.2.1 from `package-lock.json`. In 4.2, create
> the client with `timeout_ms`; the `timeout` alias is documented only in 4.3
> [D1][D2].

Bad:

> Use `timeout`; that is how the current docs show it.

The good answer identifies why an attractive current example does not apply.
