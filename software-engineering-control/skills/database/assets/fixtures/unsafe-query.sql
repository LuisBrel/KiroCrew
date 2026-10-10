WITH removed AS (
  DELETE FROM public.accounts
  WHERE status = 'test'
  RETURNING *
)
SELECT *
FROM removed;
