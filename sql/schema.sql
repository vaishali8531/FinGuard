CREATE TABLE IF NOT EXISTS transactions (
 step INTEGER NOT NULL, type TEXT NOT NULL, amount DOUBLE PRECISION NOT NULL,
 nameOrig TEXT NOT NULL, oldbalanceOrg DOUBLE PRECISION, newbalanceOrig DOUBLE PRECISION,
 nameDest TEXT NOT NULL, oldbalanceDest DOUBLE PRECISION, newbalanceDest DOUBLE PRECISION,
 isFraud SMALLINT NOT NULL CHECK (isFraud IN (0,1)),
 isFlaggedFraud SMALLINT NOT NULL CHECK (isFlaggedFraud IN (0,1))
);
CREATE INDEX IF NOT EXISTS idx_transactions_step ON transactions(step);
CREATE INDEX IF NOT EXISTS idx_transactions_type_step ON transactions(type,step);
CREATE INDEX IF NOT EXISTS idx_transactions_fraud ON transactions(isFraud);
CREATE INDEX IF NOT EXISTS idx_transactions_origin ON transactions(nameOrig);
CREATE INDEX IF NOT EXISTS idx_transactions_dest ON transactions(nameDest);
