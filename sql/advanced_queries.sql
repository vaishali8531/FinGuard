-- 37 Windowed step-over-step transaction delta
WITH v AS (SELECT step, COUNT(*) AS n FROM transactions GROUP BY step)
SELECT step,n,LAG(n) OVER (ORDER BY step) AS previous_n,n-LAG(n) OVER (ORDER BY step) AS delta FROM v ORDER BY step;
-- 38 Cumulative fraud count by step
WITH v AS (SELECT step,SUM(isFraud) AS frauds FROM transactions GROUP BY step)
SELECT step, frauds, SUM(frauds) OVER (ORDER BY step ROWS UNBOUNDED PRECEDING) AS cumulative_frauds FROM v ORDER BY step;
-- 39 Top amount per type with row number
SELECT * FROM (SELECT t.*,ROW_NUMBER() OVER(PARTITION BY type ORDER BY amount DESC) AS rn FROM transactions t) x WHERE rn<=10;
-- 40 Fraud rate relative to type totals using window function
SELECT type,isFraud,COUNT(*) AS n,COUNT(*)::numeric/SUM(COUNT(*)) OVER(PARTITION BY type) AS share FROM transactions GROUP BY type,isFraud;
-- 41 Aggregate transaction history only for senders with a fraud label
WITH fraud_senders AS (SELECT DISTINCT nameOrig FROM transactions WHERE isFraud=1)
SELECT t.nameOrig,SUM(t.amount) AS total_sent,
       COUNT(*) FILTER (WHERE t.isFraud=1) AS fraud_count
FROM transactions t JOIN fraud_senders USING(nameOrig)
GROUP BY t.nameOrig ORDER BY fraud_count DESC,total_sent DESC;
-- 42 Fraudulent senders with no earlier observed transaction in this table (CTE/subquery)
SELECT DISTINCT f.nameOrig FROM transactions f WHERE f.isFraud=1 AND NOT EXISTS
 (SELECT 1 FROM transactions p WHERE p.nameOrig=f.nameOrig AND p.step<f.step);
-- 43 Type-level high-value outliers using percentile
WITH q AS (SELECT type,percentile_cont(0.99) WITHIN GROUP(ORDER BY amount) AS p99 FROM transactions GROUP BY type)
SELECT t.type,COUNT(*) AS above_p99 FROM transactions t JOIN q USING(type) WHERE t.amount>q.p99 GROUP BY t.type;
-- 44 Label/flag agreement confusion table
SELECT isFraud,isFlaggedFraud,COUNT(*) AS n FROM transactions GROUP BY isFraud,isFlaggedFraud ORDER BY 1,2;
-- 45 Sender balance outflow ratio audit
SELECT type,AVG(amount/NULLIF(oldbalanceOrg,0)) AS mean_amount_to_opening_sender_balance FROM transactions GROUP BY type;
