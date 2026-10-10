# PostgreSQL exploration workflow

## 1. Authorize the question

Record:

- business or technical question;
- PostgreSQL database/environment label;
- approved schemas and relations;
- sensitivity (`public`, `internal`, or `restricted`);
- allowed output (`aggregate-only`, `local-redacted`, or `raw-local`);
- maximum rows and timeouts; and
- the decision the result supports.

Never place credentials, DSNs, hostnames containing secrets, or tokens in the
plan.

## 2. Verify posture

Use the existing adapter to verify, without changing configuration:

```sql
SELECT current_user AS role_name,
       r.rolsuper, r.rolbypassrls, r.rolcreaterole, r.rolcreatedb, r.rolreplication,
       (SELECT count(*) FROM pg_catalog.pg_auth_members m
        WHERE m.member = r.oid) AS member_of_roles,
       current_setting('server_version') AS server_version,
       current_setting('transaction_read_only') AS transaction_read_only,
       current_setting('statement_timeout') AS statement_timeout,
       current_setting('lock_timeout') AS lock_timeout
FROM pg_catalog.pg_roles r
WHERE r.rolname = current_user
LIMIT 1;
```

Run it in the same session that will run the query. Stop unless every
`rol*` column is false, `member_of_roles` is 0 and `transaction_read_only` is
`on`. Copy `rolsuper` and `rolbypassrls` into the plan as `role_superuser` and
`role_bypassrls`. Its own plan uses `approved_scope: ["pg_catalog.pg_roles",
"pg_catalog.pg_auth_members"]` and `reviewed_functions: ["current_setting"]`.
Do not query password hashes or role secrets. If posture cannot be
verified, degrade to a query draft and let the user run it.

## 3. Discover minimally

Inspect only approved schemas. Start with relation and column metadata, then
small aggregate profiles. Do not sample raw rows until the question requires
them and output handling allows them.

Useful discovery sequence:

1. approved relations and approximate sizes;
2. columns, types, nullability, and keys;
3. relevant foreign-key relationships;
4. date range and null counts;
5. bounded sample only if necessary.

Each discovery query gets its own guarded plan.

## 4. Define grain before SQL

Write one sentence:

> One output row represents `<grain>` after filtering `<population>` as of
> `<timestamp/timezone>`.

Then define numerator, denominator, deduplication key, null behavior, and time
boundary. This prevents technically valid queries that answer the wrong
question.

## 5. Guard, execute once, inspect

Review each function call before running the guard. Keep `reviewed_functions`
empty when every function is on the known-pure list; otherwise list only exact
names whose definitions and effects were inspected. Run
`postgres_guard.py check`. Execute the exact validated SQL once. If SQL changes, validate
again. Record returned row count and whether the adapter truncated results.

## 6. Analyze and stop

Separate:

- observed result;
- data quality caveats;
- interpretation;
- alternative explanations; and
- next read-only query, if one would change the decision.

## Good and bad scopes

Good:

> Count active subscriptions by plan for 2026-07, using
> `analytics.subscription_daily`; aggregate-only, at most 50 rows.

Bad:

> Explore production and see what is interesting.

The bad request has no relation boundary, data minimization, or stop condition.
