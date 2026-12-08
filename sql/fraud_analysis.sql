-- 21 Fraud share by type
SELECT type, AVG(isFraud::numeric) AS fraud_rate FROM transactions GROUP BY type ORDER BY fraud_rate DESC;
-- 22 Fraud trend by step
SELECT step, SUM(isFraud) AS fraud_count, COUNT(*) AS total FROM transactions GROUP BY step ORDER BY step;
-- 23 Flag recall against dataset labels (for retrospective comparison only)
SELECT SUM(CASE WHEN isFlaggedFraud=1 AND isFraud=1 THEN 1 ELSE 0 END) AS flagged_true_positive,
       SUM(CASE WHEN isFlaggedFraud=1 AND isFraud=0 THEN 1 ELSE 0 END) AS flagged_false_positive FROM transactions;
-- 24 Amount bands
SELECT CASE WHEN amount<1000 THEN '<1k' WHEN amount<10000 THEN '1k-10k' WHEN amount<100000 THEN '10k-100k' ELSE '100k+' END AS band,
       COUNT(*) AS transactions, SUM(isFraud) AS frauds FROM transactions GROUP BY band ORDER BY band;
-- 25 Balance inconsistency: post-event retrospective audit only
SELECT type, COUNT(*) AS rows_with_sender_mismatch FROM transactions
WHERE ABS(newbalanceOrig-(oldbalanceOrg-amount))>0.01 GROUP BY type;
-- 26 Balance inconsistency recipient
SELECT type, COUNT(*) AS rows_with_recipient_mismatch FROM transactions
WHERE ABS(newbalanceDest-(oldbalanceDest+amount))>0.01 GROUP BY type;
-- 27 Fraud amounts over type-specific mean
WITH m AS (SELECT type, AVG(amount) AS mean_amount FROM transactions GROUP BY type)
SELECT t.* FROM transactions t JOIN m USING(type) WHERE t.isFraud=1 AND t.amount>m.mean_amount;
-- 28 Daily-like simulated groups of 24 steps
SELECT (step/24) AS simulated_day, COUNT(*) AS transactions, SUM(isFraud) AS frauds FROM transactions GROUP BY simulated_day ORDER BY simulated_day;
-- 29 Fraud value share
SELECT SUM(amount) FILTER (WHERE isFraud=1)/NULLIF(SUM(amount),0) AS fraud_value_share FROM transactions;
-- 30 Fraud by type and flag state
SELECT type, isFlaggedFraud, COUNT(*) AS transactions, SUM(isFraud) AS frauds FROM transactions GROUP BY type,isFlaggedFraud ORDER BY type,isFlaggedFraud;
