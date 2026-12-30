import sys
from collections import defaultdict

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RULE_WEIGHT, ML_WEIGHT = 0.6, 0.4   # how the two scores are combined
THRESHOLDS = (50000, 100000)        # approval limits that fraudsters stay just below

df = pd.read_csv("payments.csv", parse_dates=["payment_date"], dtype={"bank_account": str})
df = df.sort_values(["payment_date", "payment_id"]).reset_index(drop=True)

# ---------- features shared by the rules and the model ----------
df["vendor_median"] = df.groupby("vendor_id")["amount"].transform("median")
df["ratio"] = df["amount"] / df["vendor_median"]
df["is_round"] = (df["amount"] % 1000 == 0) & (df["amount"] >= 10000)
df["is_weekend"] = (df["payment_date"].dt.day_of_week >= 5).astype(int)
gap = df.groupby("vendor_id")["payment_date"].diff().dt.days
df["days_since_prev"] = gap.fillna(gap.median())
df["vendor_count"] = df.groupby("vendor_id")["payment_id"].transform("count")

# ---------- step 2: rules (each one adds points and a reason) ----------
points = [0.0] * len(df)
reasons = [[] for _ in range(len(df))]
seen_inv, seen_amt = {}, {}
seen_acct, n_prior = defaultdict(set), defaultdict(int)

for i, r in df.iterrows():
    v, d, amt = r.vendor_id, r.payment_date, round(r.amount, 2)
    # rule 1: duplicates (only looks at EARLIER payments, like a live system would)
    prev = seen_inv.get((v, r.invoice_no))
    if prev and (d - prev[0]).days <= 60:
        points[i] += 0.9
        reasons[i].append(f"duplicate of {prev[1]}: same vendor and invoice no, paid {(d - prev[0]).days} days earlier")
    else:
        prev = seen_amt.get((v, amt))
        if prev and (d - prev[0]).days <= 30 and not r.is_round:
            points[i] += 0.5
            reasons[i].append(f"same exact amount as {prev[1]} for this vendor, {(d - prev[0]).days} days earlier")
    seen_inv.setdefault((v, r.invoice_no), (d, r.payment_id))
    seen_amt[(v, amt)] = (d, r.payment_id)
    # rule 2: bank account change (a new account for a vendor we have paid 3+ times)
    if n_prior[v] >= 3 and r.bank_account not in seen_acct[v]:
        points[i] += 0.5
        reasons[i].append("first time this bank account is used for the vendor")
        if r.ratio >= 2.5:
            points[i] += 0.4
            reasons[i].append(f"and the amount is {r.ratio:.1f}x the vendor's median")
    seen_acct[v].add(r.bank_account)
    n_prior[v] += 1
    # rule 3: round amounts, and round amounts just below an approval limit
    if r.is_round:
        points[i] += 0.25
        reasons[i].append(f"round amount Rs.{amt:,.0f}")
    if amt % 100 == 0:
        for t in THRESHOLDS:
            if 0.95 * t <= amt < t:
                points[i] += 0.7
                reasons[i].append(f"round amount just below the Rs.{t:,} approval limit")

df["rule_score"] = np.minimum(1.0, points)

# ---------- step 3: Isolation Forest (no labels used) ----------
feat = pd.DataFrame({
    "log_amount": np.log1p(df["amount"]),
    "ratio": df["ratio"].clip(upper=30),
    "days_since_prev": np.log1p(df["days_since_prev"]),
    "is_weekend": df["is_weekend"],
    "is_round": df["is_round"].astype(int),
    "vendor_count": np.log1p(df["vendor_count"]),
})
iso = IsolationForest(n_estimators=300, contamination=0.02, random_state=42, n_jobs=-1).fit(feat)
raw = -iso.score_samples(feat)  # higher = easier to isolate = more unusual
df["ml_score"] = (raw - raw.min()) / (raw.max() - raw.min())

# which feature made this row unusual? (robust z-score against all payments)
mad = (feat - feat.median()).abs().median() * 1.4826 + 1e-9
driver = ((feat - feat.median()) / mad).abs().idxmax(axis=1)


def ml_reason(i):
    d = driver[i]
    if d in ("ratio", "log_amount"):
        return f"amount is {df.at[i, 'ratio']:.1f}x the vendor's median"
    if d == "days_since_prev":
        return f"unusual gap since the vendor's previous payment ({df.at[i, 'days_since_prev']:.0f} days)"
    if d == "is_weekend":
        return "paid on a weekend"
    if d == "is_round":
        return "round amount"
    return "unusual vendor activity"


# ---------- step 4: combine scores and write reasons ----------
df["risk_score"] = (RULE_WEIGHT * df["rule_score"] + ML_WEIGHT * df["ml_score"]).round(3)
texts = []
for i in range(len(df)):
    parts = list(reasons[i])
    if df.at[i, "ml_score"] >= 0.5:
        parts.append(f"ML: {ml_reason(i)} (anomaly score {df.at[i, 'ml_score']:.2f})")
    texts.append("; ".join(parts) if parts else "no rule fired, low anomaly score")
df["reasons"] = texts
df["rank"] = df["risk_score"].rank(ascending=False, method="first").astype(int)

# ---------- step 5: evaluation (labels are used ONLY here) ----------
lab = pd.read_csv("labels.csv").fillna("").set_index("payment_id")
df["is_fraud"] = df["payment_id"].map(lab["is_fraud"]).astype(int)
df["fraud_type"] = df["payment_id"].map(lab["fraud_type"])
total_fraud = int(df["is_fraud"].sum())


def top(col, k):
    return df.sort_values([col, "payment_id"], ascending=[False, True]).head(k)


methods = {"rules only": "rule_score", "Isolation Forest only": "ml_score", "combined": "risk_score"}
table = []
for name, col in methods.items():
    table.append({"method": name,
                  "precision@10": round(top(col, 10)["is_fraud"].mean(), 2),
                  "precision@50": round(top(col, 50)["is_fraud"].mean(), 2),
                  "recall@100": round(top(col, 100)["is_fraud"].sum() / total_fraud, 2)})
table = pd.DataFrame(table)

types = [t for t in sorted(df["fraud_type"].unique()) if t]
by_type = []
for t in types:
    tot = int((df["fraud_type"] == t).sum())
    row = {"fraud type": t}
    for name, col in methods.items():
        row[name] = f"{int((top(col, 100)['fraud_type'] == t).sum())}/{tot}"
    by_type.append(row)
by_type = pd.DataFrame(by_type)

# ---------- outputs ----------
cols = ["rank", "payment_id", "vendor_id", "payment_date", "amount", "bank_account", "invoice_no",
        "rule_score", "ml_score", "risk_score", "reasons", "is_fraud", "fraud_type"]
df.sort_values("rank")[cols].to_csv("scored_payments.csv", index=False)

lines = ["# Top 10 riskiest payments", "",
         "| Rank | Payment | Vendor | Date | Amount | Risk | Reason | Seeded fraud? |",
         "|---|---|---|---|---|---|---|---|"]
for _, r in df.sort_values("rank").head(10).iterrows():
    verdict = f"yes ({r.fraud_type})" if r.is_fraud else "no (false positive)"
    lines.append(f"| {r['rank']} | {r.payment_id} | {r.vendor_id} | {r.payment_date:%Y-%m-%d} | "
                 f"Rs.{r.amount:,.2f} | {r.risk_score:.2f} | {r.reasons[:170].replace('|', '/')} | {verdict} |")
p10 = top("risk_score", 10)["is_fraud"].mean()
fp50 = int(50 - top("risk_score", 50)["is_fraud"].sum())
lines += ["", f"**precision@10 = {p10:.2f}** ({int(p10 * 10)} of the top 10 are seeded fraud)", "",
          "## Method comparison (total seeded fraud: %d)" % total_fraud, "",
          table.to_markdown(index=False) if hasattr(table, "to_markdown") else table.to_string(index=False), "",
          "## Seeded fraud found in the top 100, by type", "",
          by_type.to_string(index=False), "", f"False positives in the top 50: {fp50}", "",
          "## Notes", "", "(write 3 lines: what rules caught, what only ML caught, what you would change)", ""]
open("top10.md", "w", encoding="utf-8").write("\n".join(lines))

print("TOP 10")
for _, r in df.sort_values("rank").head(10).iterrows():
    mark = "FRAUD" if r.is_fraud else "false positive"
    print(f"{r['rank']:>2}  {r.payment_id}  {r.vendor_id}  Rs.{r.amount:>12,.2f}  risk {r.risk_score:.2f}  [{mark}]")
    print(f"      {r.reasons[:150]}")
print(f"\nprecision@10 (combined) = {p10:.2f}")
print(f"\n{table.to_string(index=False)}")
print(f"\nSeeded fraud found in the top 100, by type:\n{by_type.to_string(index=False)}")
print(f"\nFalse positives in the top 50: {fp50}")
print("\nSaved scored_payments.csv and top10.md")