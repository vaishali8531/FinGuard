-- 1
SELECT COUNT(*) AS transaction_count FROM transactions;
-- 2
SELECT SUM(amount) AS total_value FROM transactions;
-- 3
SELECT AVG(amount) AS average_amount FROM transactions;
-- 4
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY amount) AS median_amount FROM transactions;
-- 5
SELECT MIN(step), MAX(step), COUNT(DISTINCT step) AS active_steps FROM transactions;
-- 6
SELECT type, COUNT(*) AS transactions FROM transactions GROUP BY type ORDER BY transactions DESC;
-- 7
SELECT type, SUM(amount) AS total_value FROM transactions GROUP BY type ORDER BY total_value DESC;
-- 8
SELECT type, AVG(amount) AS average_amount FROM transactions GROUP BY type;
-- 9
SELECT step, COUNT(*) AS transactions FROM transactions GROUP BY step ORDER BY step;
-- 10
SELECT step, SUM(amount) AS value FROM transactions GROUP BY step ORDER BY step;
-- 11
SELECT type, COUNT(*) FILTER (WHERE isFraud=1) AS frauds FROM transactions GROUP BY type;
-- 12
SELECT COUNT(*) FILTER (WHERE isFraud=1) AS fraud_count, COUNT(*) AS total,
       COUNT(*) FILTER (WHERE isFraud=1)::numeric/NULLIF(COUNT(*),0) AS fraud_rate FROM transactions;
-- 13
SELECT isFraud, COUNT(*) AS transactions, AVG(amount) AS avg_amount FROM transactions GROUP BY isFraud;
-- 14
SELECT type, AVG(amount) FILTER (WHERE isFraud=1) AS avg_fraud_amount FROM transactions GROUP BY type;
-- 15
SELECT type, SUM(amount) FILTER (WHERE isFraud=1) AS fraud_value FROM transactions GROUP BY type;
-- 16
SELECT * FROM transactions WHERE amount >= 1000000 ORDER BY amount DESC LIMIT 100;
-- 17
SELECT nameOrig, COUNT(*) AS tx_count, SUM(amount) AS total_sent FROM transactions GROUP BY nameOrig ORDER BY tx_count DESC LIMIT 100;
-- 18
SELECT nameDest, COUNT(*) AS tx_count, SUM(amount) AS total_received FROM transactions GROUP BY nameDest ORDER BY total_received DESC LIMIT 100;
-- 19
SELECT nameOrig, COUNT(*) AS fraud_count FROM transactions WHERE isFraud=1 GROUP BY nameOrig ORDER BY fraud_count DESC;
-- 20
SELECT nameDest, COUNT(*) AS fraud_count FROM transactions WHERE isFraud=1 GROUP BY nameDest ORDER BY fraud_count DESC;
