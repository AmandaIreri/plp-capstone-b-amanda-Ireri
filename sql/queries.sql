-- PesaPap capstone: SQL on pesapap.db (SQLite). Tables: users, transactions, acquisition_spend.
-- Value = successful transactions with known amount. M3 retention = active on days 61-90 after signup.
-- Signup-based metrics use MATURE cohorts only (signed up by 2026-06, so >= 90 days of history).

-- [Q1] Which channels activate the most signups? (JOIN + GROUP BY)
SELECT u.acquisition_channel AS channel, COUNT(DISTINCT u.user_id) AS signups,
  COUNT(DISTINCT t.user_id) AS activated,
  ROUND(100.0 * COUNT(DISTINCT t.user_id) / COUNT(DISTINCT u.user_id), 1) AS activation_pct
FROM users u
LEFT JOIN transactions t ON t.user_id = u.user_id AND t.status = 'success'
  AND julianday(t.txn_date) - julianday(u.signup_date) <= 14
WHERE u.signup_month <= '2026-06' GROUP BY u.acquisition_channel ORDER BY activation_pct DESC;

-- [Q2] Which counties are big enough to judge, and what is value per signup? (GROUP BY + HAVING)
SELECT u.county, COUNT(DISTINCT u.user_id) AS signups, ROUND(SUM(t.amount)) AS tpv_kes,
  ROUND(SUM(t.amount) / COUNT(DISTINCT u.user_id)) AS tpv_per_signup
FROM users u LEFT JOIN transactions t ON t.user_id = u.user_id AND t.status = 'success'
WHERE u.signup_month <= '2026-06' GROUP BY u.county HAVING COUNT(DISTINCT u.user_id) >= 300 ORDER BY tpv_per_signup DESC;

-- [Q3] How is monthly value trending? (CTE + window function LAG)
WITH m AS (SELECT txn_month AS month, SUM(amount) AS tpv, COUNT(DISTINCT user_id) AS active_users
           FROM transactions WHERE status = 'success' GROUP BY txn_month)
SELECT month, ROUND(tpv) AS tpv_kes, active_users,
  ROUND(100.0 * (tpv - LAG(tpv) OVER (ORDER BY month)) / LAG(tpv) OVER (ORDER BY month), 1) AS mom_pct
FROM m ORDER BY month;

-- [Q4] What is the top product by value in each channel? (window function RANK)
WITH p AS (SELECT u.acquisition_channel AS channel, t.product, SUM(t.amount) AS tpv
           FROM transactions t JOIN users u ON u.user_id = t.user_id WHERE t.status = 'success'
           GROUP BY 1, 2)
SELECT channel, product, ROUND(tpv) AS tpv_kes,
  ROUND(100.0 * tpv / SUM(tpv) OVER (PARTITION BY channel), 1) AS share_pct,
  RANK() OVER (PARTITION BY channel ORDER BY tpv DESC) AS rnk
FROM p ORDER BY channel, rnk;

-- [Q5] Where is churn concentrated? M3 retention by channel (CTE + CASE WHEN)
WITH a AS (SELECT DISTINCT t.user_id FROM transactions t JOIN users u ON u.user_id = t.user_id
           WHERE t.status = 'success' AND julianday(t.txn_date) - julianday(u.signup_date) BETWEEN 60 AND 89)
SELECT u.acquisition_channel AS channel, COUNT(*) AS signups,
  SUM(CASE WHEN a.user_id IS NOT NULL THEN 1 ELSE 0 END) AS retained_m3,
  ROUND(100.0 * SUM(CASE WHEN a.user_id IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS m3_retention_pct
FROM users u LEFT JOIN a ON a.user_id = u.user_id WHERE u.signup_month <= '2026-06'
GROUP BY 1 ORDER BY m3_retention_pct DESC;

-- [Q6] Does spend pay back? Cost and revenue per signup by channel (CTEs + JOIN)
WITH s AS (SELECT channel, SUM(spend_kes) AS spend FROM acquisition_spend WHERE month <= '2026-06' GROUP BY channel),
 n AS (SELECT acquisition_channel AS channel, COUNT(*) AS signups FROM users WHERE signup_month <= '2026-06' GROUP BY 1),
 r AS (SELECT u.acquisition_channel AS channel, SUM(t.amount * CASE t.product WHEN 'Send Money' THEN .02
   WHEN 'Pay Bill' THEN .015 WHEN 'Buy Goods' THEN .01 WHEN 'Airtime' THEN .05 ELSE .03 END) AS rev
   FROM transactions t JOIN users u ON u.user_id = t.user_id WHERE t.status = 'success' AND u.signup_month <= '2026-06' GROUP BY 1)
SELECT n.channel, n.signups, ROUND(s.spend / n.signups) AS cac_kes, ROUND(r.rev / n.signups) AS revenue_per_signup,
  ROUND(r.rev / s.spend, 2) AS revenue_per_kes_spent
FROM n JOIN s ON s.channel = n.channel JOIN r ON r.channel = n.channel ORDER BY revenue_per_kes_spent DESC;

-- [Q7] Does early activity predict retention? 3+ transactions in week 1 (CTE + CASE WHEN)
WITH w AS (SELECT t.user_id, COUNT(*) AS wk1 FROM transactions t JOIN users u ON u.user_id = t.user_id
           WHERE t.status = 'success' AND julianday(t.txn_date) - julianday(u.signup_date) < 7 GROUP BY 1),
 a AS (SELECT DISTINCT t.user_id FROM transactions t JOIN users u ON u.user_id = t.user_id
       WHERE t.status = 'success' AND julianday(t.txn_date) - julianday(u.signup_date) BETWEEN 60 AND 89)
SELECT CASE WHEN COALESCE(w.wk1, 0) >= 3 THEN '3+ in week 1' ELSE 'under 3 in week 1' END AS early_activity,
  COUNT(*) AS signups, ROUND(100.0 * SUM(a.user_id IS NOT NULL) / COUNT(*), 1) AS m3_retention_pct
FROM users u LEFT JOIN w ON w.user_id = u.user_id LEFT JOIN a ON a.user_id = u.user_id WHERE u.signup_month <= '2026-06' GROUP BY 1;
