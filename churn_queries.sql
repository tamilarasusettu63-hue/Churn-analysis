-- Churn KPI queries (SQLite / standard SQL). Table: customers (loaded from data/customers_synthetic.csv)
-- Quick run: sqlite3 :memory: ".mode csv" ".import data/customers_synthetic.csv customers" ".read churn_queries.sql"

-- Q1. Overall churned share and monthly churn rate (events per customer-month at risk)
SELECT COUNT(*) AS customers,
       ROUND(100.0 * SUM(churned) / COUNT(*), 1)              AS churned_share_pct,
       ROUND(100.0 * SUM(churned) / SUM(tenure_months), 2)    AS monthly_churn_pct
FROM customers;

-- Q2. Monthly churn rate by contract type
SELECT contract, COUNT(*) AS customers,
       ROUND(100.0 * SUM(churned) / SUM(tenure_months), 2) AS monthly_churn_pct
FROM customers
GROUP BY contract
ORDER BY monthly_churn_pct DESC;

-- Q3. Unit economics by channel: CAC, LTV (70% margin assumption) and LTV:CAC
SELECT channel,
       ROUND(AVG(acquisition_cost), 0)                               AS cac,
       ROUND(AVG(monthly_fee) * 0.70 /
             (1.0 * SUM(churned) / SUM(tenure_months)), 0)           AS ltv,
       ROUND(AVG(monthly_fee) * 0.70 /
             (1.0 * SUM(churned) / SUM(tenure_months)) / AVG(acquisition_cost), 2) AS ltv_to_cac
FROM customers
GROUP BY channel
ORDER BY ltv_to_cac DESC;

-- Q4. Churn by engagement band (a leading indicator)
SELECT CASE WHEN logins_last_30d < 8 THEN '0-7 logins'
            WHEN logins_last_30d < 15 THEN '8-14 logins'
            ELSE '15+ logins' END AS engagement,
       COUNT(*) AS customers,
       ROUND(100.0 * SUM(churned) / SUM(tenure_months), 2) AS monthly_churn_pct
FROM customers
GROUP BY engagement
ORDER BY monthly_churn_pct DESC;

-- Q5. Active customers at highest risk (monthly contract + low logins + 3+ tickets): a call list for retention
SELECT customer_id, plan, channel, monthly_fee, logins_last_30d, support_tickets
FROM customers
WHERE churned = 0
  AND contract = 'Monthly'
  AND logins_last_30d < 8
  AND support_tickets >= 3
ORDER BY monthly_fee DESC
LIMIT 10;

-- Q6. Monthly revenue at risk in that high-risk group
SELECT COUNT(*) AS at_risk_customers, SUM(monthly_fee) AS monthly_revenue_at_risk
FROM customers
WHERE churned = 0 AND contract = 'Monthly' AND logins_last_30d < 8 AND support_tickets >= 3;

-- Q7. Share of customers lost within their first 3 months, by channel
SELECT channel,
       ROUND(100.0 * SUM(CASE WHEN churned = 1 AND tenure_months <= 3 THEN 1 ELSE 0 END) / COUNT(*), 1) AS early_churn_pct
FROM customers
GROUP BY channel
ORDER BY early_churn_pct DESC;
