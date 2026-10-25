# When two numbers should match

Read this when two reports, an app and a dashboard, or a feed and an export disagree on one metric, and someone
asks why or which one is right. Stay read-only: offer fixes as options.

## Order of work

1. Write the report skeleton first, every section marked NOT CHECKED, then fill it as numbers land. Every number
   carries its source and its data time.
2. Pin the exact view on each side: which widget or tab, every active filter (including the defaults it opens
   with), the refresh time, the unit (rows, items, quantities), the reference date and the time zone.
3. Prove both sides read the same input before comparing their logic: name the file, object or table each one
   really used, with its size and modified time. Run both on one fixed snapshot. If they now agree, the cause was
   freshness or caching.
4. Recompute the other side's figure from its exported rows until both the grand total and one sub-group match
   exactly: sum of a quantity, count of rows, or count of distinct ids.
5. Bridge row by row on a shared key: rows only on the left, rows only on the right, and the measure difference
   on matched rows. The bridge closes only when right total minus left total equals those three parts.
6. Give every mismatched row a cause, one rule at a time, with row and unit counts. Keep an "other" bucket and
   report its size.

## Rules

- When two totals differ, do not fix the classifier first. Prove input parity, then compare logic.
- When two totals are equal, do not conclude the rows are equal. Compare stable ids.
- When a record repeats once per period in one source, do not compare its total with a once-counted total. Only
  compare figures with the same grain and unit.
- When a dashboard opens on a default filter, do not compare against it unchanged: it is often a stale period.
- When the person asking has a theory (week numbering, an inclusive end date, a year boundary), do not skip it.
  Test it and give its size, even when the answer is zero.
- When a third dataset is offered as the tie-break, do not trust its lean until you check calibration: on rows
  where both rules agree, how often does it agree with them? If rarely, it measures something else.
- When a file's modified time is recent, do not take it as the data date. Read the timestamp inside the data.
- When keying on ids from a system whose ids are case-sensitive, do not lower-case them before a join.
