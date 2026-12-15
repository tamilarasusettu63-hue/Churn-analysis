"""Generate a synthetic subscription-customer dataset (practice data, not real)."""
import numpy as np, pandas as pd
rng = np.random.default_rng(62)
N, END = 2400, pd.Timestamp("2026-11-30")
cust = pd.DataFrame({"customer_id": np.arange(1, N + 1)})
cust["signup_date"] = END - pd.to_timedelta(rng.integers(30, 24 * 30, N), unit="D")
cust["channel"] = rng.choice(["Organic", "Paid Search", "Social", "Referral"], N, p=[.30, .30, .25, .15])
cust["plan"] = rng.choice(["Basic", "Standard", "Premium"], N, p=[.45, .38, .17])
cust["contract"] = rng.choice(["Monthly", "Annual", "Two-year"], N, p=[.60, .27, .13])
cust["monthly_fee"] = cust["plan"].map({"Basic": 299, "Standard": 599, "Premium": 999})
cust["support_tickets"] = rng.poisson(1.3, N)
cust["logins_last_30d"] = np.clip(rng.normal(14, 7, N).round(), 0, 30).astype(int)
cac_base = {"Organic": 600, "Paid Search": 3500, "Social": 2400, "Referral": 1200}
cust["acquisition_cost"] = (cust["channel"].map(cac_base) * rng.normal(1, .15, N)).round(0)

mult = (cust["contract"].map({"Monthly": 1.8, "Annual": .6, "Two-year": .3})
        * cust["plan"].map({"Basic": 1.3, "Standard": 1.0, "Premium": .8})
        * cust["channel"].map({"Organic": .8, "Paid Search": 1.2, "Social": 1.4, "Referral": .7})
        * np.where(cust["support_tickets"] >= 3, 2.0, 1.0)
        * np.where(cust["logins_last_30d"] < 8, 2.2, 1.0))
hazard = np.clip(0.03 * mult, 0, .6).values
months_obs = ((END - cust["signup_date"]).dt.days // 30).values
tenure, churned = [], []
for h, m in zip(hazard, months_obs):
    ev = rng.random(m) < h
    if ev.any(): tenure.append(int(ev.argmax()) + 1); churned.append(1)
    else: tenure.append(int(m)); churned.append(0)
cust["tenure_months"], cust["churned"] = tenure, churned
cust["signup_date"] = cust["signup_date"].dt.strftime("%Y-%m-%d")
cust.to_csv("data/customers_synthetic.csv", index=False)

# Funnel by channel (synthetic): visitors -> sign-ups -> paying customers
rows = []
for ch, vis in {"Organic": 52000, "Paid Search": 61000, "Social": 70000, "Referral": 12000}.items():
    paying = (cust["channel"] == ch).sum()
    signups = int(paying / {"Organic": .30, "Paid Search": .24, "Social": .18, "Referral": .50}[ch])
    rows.append({"channel": ch, "visitors": vis, "signups": signups, "paying_customers": int(paying)})
pd.DataFrame(rows).to_csv("data/funnel_synthetic.csv", index=False)
print(cust["churned"].mean().round(3), cust.shape)
