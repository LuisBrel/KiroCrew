# Data analysis output

## Required order

1. **Answer** - the observed result, not a restatement of the query.
2. **Scope** - PostgreSQL version, database label, approved relations, as-of
   timestamp, timezone, filters, and output grain.
3. **Method** - exact metric definition, denominator, null/deduplication rules,
   query hash or SQL excerpt, and parameters.
4. **Quality** - missingness, truncation, stale partitions, joins that can
   multiply rows, and other data limitations.
5. **Interpretation** - what the result supports and what it does not.
6. **Next check** - only if another bounded query could change the decision.

## Good output

> Active subscriptions were 12.4% lower in 2026-07 than 2026-06.
>
> Scope: PostgreSQL 15.6, `analytics.subscription_daily`, Europe/Madrid,
> one row per plan-month, aggregate-only. "Active" means status `active` on the
> final daily snapshot. Accounts with no plan were retained as `unknown`.
>
> Limitation: the 2026-07-28 partition arrived six hours late, so the comparison
> is as of 2026-07-29 08:00 CEST. This query does not establish why the count
> changed.

## Bad output

> Customers are churning because the new pricing is unpopular.

The query may observe a count change; it does not establish customer motive or
causation.
