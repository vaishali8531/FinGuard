-- 31 Sender concentration ranking
SELECT nameOrig, SUM(amount) AS sent_value, RANK() OVER (ORDER BY SUM(amount) DESC) AS value_rank
FROM transactions GROUP BY nameOrig ORDER BY value_rank LIMIT 100;
-- 32 Recipient concentration ranking
SELECT nameDest, SUM(amount) AS received_value, DENSE_RANK() OVER (ORDER BY SUM(amount) DESC) AS value_rank
FROM transactions GROUP BY nameDest ORDER BY value_rank LIMIT 100;
-- 33 Sender activity by type
SELECT nameOrig, type, COUNT(*) AS tx_count FROM transactions GROUP BY nameOrig,type ORDER BY tx_count DESC LIMIT 200;
-- 34 Repeated sender activity
SELECT nameOrig, COUNT(*) AS tx_count FROM transactions GROUP BY nameOrig HAVING COUNT(*)>10 ORDER BY tx_count DESC;
-- 35 Recipients receiving from multiple origin accounts
SELECT nameDest, COUNT(DISTINCT nameOrig) AS distinct_senders FROM transactions GROUP BY nameDest HAVING COUNT(DISTINCT nameOrig)>1 ORDER BY distinct_senders DESC;
-- 36 Average first-to-last step activity span
SELECT nameOrig, MIN(step) AS first_step, MAX(step) AS last_step, COUNT(*) AS tx_count FROM transactions GROUP BY nameOrig ORDER BY tx_count DESC LIMIT 100;
