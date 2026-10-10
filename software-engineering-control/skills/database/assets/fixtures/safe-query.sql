SELECT plan, count(*) AS subscriptions
FROM analytics.subscription_daily
WHERE snapshot_date >= :start_date
  AND snapshot_date < :end_date
GROUP BY plan
ORDER BY subscriptions DESC
LIMIT 50;
