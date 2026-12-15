"""Churn & customer KPI analysis. Run: python analysis.py  (needs pandas numpy matplotlib scikit-learn)"""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

GROSS_MARGIN = 0.70   # assumption: 70% of revenue is gross profit
df = pd.read_csv("data/customers_synthetic.csv")
funnel = pd.read_csv("data/funnel_synthetic.csv")

# ---- 1. Headline KPIs -------------------------------------------------------
def monthly_churn(g):            # churn events per customer-month at risk
    return g["churned"].sum() / g["tenure_months"].sum()

overall_share = df["churned"].mean()
m_churn = monthly_churn(df)
arpu = df["monthly_fee"].mean()
ltv = arpu * GROSS_MARGIN / m_churn
cac = df["acquisition_cost"].mean()
kpi = pd.Series({"customers": len(df), "churned_share_pct": overall_share * 100,
                 "monthly_churn_pct": m_churn * 100, "ARPU": arpu, "CAC": cac,
                 "LTV": ltv, "LTV_to_CAC": ltv / cac, "avg_lifetime_months": 1 / m_churn}).round(2)
kpi.to_csv("outputs/kpi_summary.csv", header=["value"])
print("HEADLINE KPIs\n", kpi.to_string(), "\n")

# ---- 2. Churn by segment ----------------------------------------------------
df["ticket_group"] = pd.cut(df["support_tickets"], [-1, 0, 2, 99], labels=["0", "1-2", "3+"])
df["login_group"] = pd.cut(df["logins_last_30d"], [-1, 7, 14, 30], labels=["0-7", "8-14", "15+"])
seg = []
for col in ["contract", "plan", "channel", "ticket_group", "login_group"]:
    for k, g in df.groupby(col, observed=True):
        seg.append({"dimension": col, "segment": k, "customers": len(g),
                    "monthly_churn_pct": round(monthly_churn(g) * 100, 2)})
seg = pd.DataFrame(seg); seg.to_csv("outputs/segment_churn.csv", index=False)
print("MONTHLY CHURN % BY SEGMENT\n", seg.to_string(index=False), "\n")

# ---- 3. Retention curve (Kaplan-Meier style) by contract ---------------------
def retention(g, months=24):
    s, out = 1.0, []
    for m in range(1, months + 1):
        at_risk = (g["tenure_months"] >= m).sum()
        ev = ((g["tenure_months"] == m) & (g["churned"] == 1)).sum()
        if at_risk > 0: s *= 1 - ev / at_risk
        out.append(s)
    return out
fig, ax = plt.subplots(figsize=(8, 5))
for k, g in df.groupby("contract"):
    ax.plot(range(1, 25), np.array(retention(g)) * 100, lw=2.5, label=k)
ax.set_xlabel("Months since signup"); ax.set_ylabel("Customers still active (%)")
ax.set_title("Retention curve by contract type (synthetic data)"); ax.grid(alpha=.3); ax.legend()
fig.tight_layout(); fig.savefig("outputs/retention_by_contract.png", dpi=150); plt.close(fig)
r12 = {k: float(round(retention(g)[11] * 100, 1)) for k, g in df.groupby("contract")}
print("12-month retention % by contract:", r12, "\n")

# ---- 4. CAC, LTV and LTV:CAC by channel -------------------------------------
ch = df.groupby("channel").apply(lambda g: pd.Series({
    "customers": len(g), "monthly_churn_pct": monthly_churn(g) * 100, "ARPU": g["monthly_fee"].mean(),
    "CAC": g["acquisition_cost"].mean(),
    "LTV": g["monthly_fee"].mean() * GROSS_MARGIN / monthly_churn(g)}), include_groups=False)
ch["LTV_to_CAC"] = ch["LTV"] / ch["CAC"]
ch = ch.round(2); ch.to_csv("outputs/channel_unit_economics.csv")
print("UNIT ECONOMICS BY CHANNEL\n", ch.to_string(), "\n")
fig, ax = plt.subplots(figsize=(8, 5))
o = ch.sort_values("LTV_to_CAC")
ax.barh(o.index, o["LTV_to_CAC"], color="#38bdf8"); ax.axvline(3, color="#f97316", ls="--", label="3x rule of thumb")
ax.set_xlabel("LTV : CAC"); ax.set_title("LTV:CAC by acquisition channel (synthetic data)"); ax.legend()
fig.tight_layout(); fig.savefig("outputs/ltv_cac_by_channel.png", dpi=150); plt.close(fig)

# ---- 5. Funnel ---------------------------------------------------------------
funnel["visit_to_signup_pct"] = (funnel["signups"] / funnel["visitors"] * 100).round(2)
funnel["signup_to_paid_pct"] = (funnel["paying_customers"] / funnel["signups"] * 100).round(1)
funnel.to_csv("outputs/funnel_conversion.csv", index=False)
print("FUNNEL\n", funnel.to_string(index=False), "\n")

# ---- 6. Early-churn model (leading indicators) -------------------------------
# Target: churned within first 6 months. Only customers observed for >= 6 months (or who already churned).
d = df[(df["tenure_months"] >= 6) | (df["churned"] == 1)].copy()
d["early_churn"] = ((d["churned"] == 1) & (d["tenure_months"] <= 6)).astype(int)
X = pd.get_dummies(d[["contract", "plan", "channel", "support_tickets", "logins_last_30d"]], drop_first=True).astype(float)
Xs = (X - X.mean()) / X.std()
Xtr, Xte, ytr, yte = train_test_split(Xs, d["early_churn"], test_size=.25, random_state=0, stratify=d["early_churn"])
model = LogisticRegression(max_iter=1000).fit(Xtr, ytr)
auc = roc_auc_score(yte, model.predict_proba(Xte)[:, 1])
coef = pd.Series(model.coef_[0], index=X.columns).sort_values(key=abs, ascending=False)
print(f"EARLY-CHURN MODEL: n={len(d)}, AUC={auc:.3f}\nStandardised coefficients (larger |value| = stronger driver)\n", coef.round(2).head(8).to_string())
coef.round(3).to_csv("outputs/model_drivers.csv", header=["standardised_coefficient"])
pd.Series({"auc": round(auc, 3), "n": len(d)}).to_csv("outputs/model_metrics.csv", header=["value"])
