# Churn Analysis and Customer KPIs

> **Summary:** I analysed 2,400 synthetic subscription customers to measure churn, retention, CAC and LTV, find which segments leave fastest, and test which early signals predict churn.
> **Result:** Monthly-contract customers churn about 5.7x faster than two-year customers (7.5% vs 1.3% per month), and paid search and social acquire customers at an LTV:CAC below 3x, so retention and channel mix are the two levers to pull first.

*Course: Data Analytics, Lesson 62 (Level 3) | Portfolio work*

---

## 1. Business question
Why are customers leaving, which ones are worth acquiring, and what should the team act on first?

## 2. Data
`data/customers_synthetic.csv` (2,400 customers) and `data/funnel_synthetic.csv`. **Both are synthetic, generated for practice** by `generate_data.py`. Fields: signup date, channel, plan, contract, monthly fee, support tickets, logins in last 30 days, acquisition cost, tenure in months, churned flag.

## 3. KPIs chosen (few and clear)
| KPI | Definition | Value |
|---|---|---|
| Churned share | Customers who left / all customers | 41.0% |
| Monthly churn rate | Churn events / customer-months at risk | 4.91% |
| ARPU | Average monthly fee | ₹528 |
| CAC | Average acquisition cost | ₹2,020 |
| LTV | ARPU x 70% margin / monthly churn | ₹7,536 |
| LTV : CAC | LTV divided by CAC | 3.7x |

Assumptions: 70% gross margin (a chosen figure, not measured); LTV uses a constant churn rate, which is a simplification.

## 4. Findings
**Who churns (monthly churn rate)**
| Segment | Monthly churn | Note |
|---|---|---|
| Monthly contract | 7.53% | 12-month retention only 40% |
| Annual contract | 2.62% | 12-month retention 70% |
| Two-year contract | 1.33% | 12-month retention 84% |
| 0-7 logins in last 30 days | 8.88% | vs 4.01% for 15+ logins |
| 3+ support tickets | 8.16% | vs about 4.3-4.6% for 0-2 tickets |
| Basic plan | 5.86% | Premium is 3.35% |

**Which channels pay back**
| Channel | CAC | LTV | LTV : CAC | Signup-to-paid |
|---|---|---|---|---|
| Organic | ₹594 | ₹9,164 | 15.4x | 30% |
| Referral | ₹1,200 | ₹9,870 | 8.2x | 50% |
| Social | ₹2,403 | ₹5,922 | 2.5x | 18% |
| Paid search | ₹3,502 | ₹6,780 | 1.9x | 24% |

**Leading vs lagging indicators:** churn itself is lagging (it confirms the loss). Low logins and repeated support tickets are leading indicators. A logistic regression predicting churn in the first 6 months (n = 1,917, AUC 0.73 on a held-out 25%) ranks monthly contract, low logins, social channel and support tickets as the strongest drivers.

![Retention by contract](outputs/retention_by_contract.png)
![LTV:CAC by channel](outputs/ltv_cac_by_channel.png)

## 5. Recommendations
1. **Move monthly customers to annual plans** with an incentive; this is the biggest gap in the data.
2. **Trigger retention outreach** when logins fall below 8 in 30 days or a customer raises 3+ tickets. The SQL query `Q5` lists these accounts (5 customers, ₹2,795 monthly revenue in this sample).
3. **Rebalance acquisition spend** away from social and paid search, or improve their onboarding, until LTV:CAC clears about 3x. Grow referral and organic.
4. Track a small dashboard: monthly churn, 12-month retention, LTV:CAC by channel, share of high-risk accounts.

## 6. Limitations
- Synthetic data, so findings show the method, not a real business. The churn drivers were built into the generator.
- Patterns are associations, not proof of cause (for example, does a contract type reduce churn, or do loyal customers pick it?).
- Constant-churn LTV ignores discounting and changing behaviour; CAC excludes overheads.
- The funnel table is simple and does not cover returning visitors.

## 7. Files
| File | Purpose |
|---|---|
| `generate_data.py` | Builds the synthetic datasets |
| `analysis.py` | KPIs, segments, retention, unit economics, churn model |
| `churn_queries.sql` | 7 SQL queries for the same KPIs (tested on SQLite) |
| `outputs/` | KPI tables, segment churn, charts, model drivers |

## 8. Reflection
*(Add your own notes here before submitting: what you learned, what surprised you, what you would test next.)*
