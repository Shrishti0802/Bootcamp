import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N_VENDORS, N_NORMAL = 60, 4900
START, DAYS = pd.Timestamp("2026-01-01"), 181

vendors = [f"V{i:03d}" for i in range(1, N_VENDORS + 1)]
median = {v: float(np.clip(rng.lognormal(np.log(15000), 0.8), 2000, 120000)) for v in vendors}
account = {v: f"50{rng.integers(10**9, 10**10 - 1)}" for v in vendors}
approvers = ["Asha", "Ravi", "Meena", "Kiran", "Farah", "John"]
weights = rng.dirichlet(np.ones(N_VENDORS) * 2)


def pick_vendor():
    return vendors[int(rng.choice(N_VENDORS, p=weights))]


def random_date():
    while True:
        d = START + pd.Timedelta(days=int(rng.integers(0, DAYS)))
        if d.dayofweek < 5 or rng.random() < 0.03:  # weekends are rare
            return d


rows = []
for k in range(N_NORMAL):
    v = pick_vendor()
    amt = round(median[v] * rng.lognormal(0, 0.25), 2)
    if rng.random() < 0.03:  # legitimate round amounts (rent, retainers): look suspicious but are fine
        amt = float(max(10000, round(amt / 1000) * 1000))
    rows.append({"vendor_id": v, "invoice_no": f"INV-{v[1:]}-{k:05d}", "payment_date": random_date(),
                 "amount": amt, "bank_account": account[v], "approver": str(rng.choice(approvers)),
                 "fraud_type": ""})
normal = list(rows)

for _ in range(25):  # 1. duplicate payment: same vendor, invoice and amount, paid again days later
    r = dict(normal[int(rng.integers(0, len(normal)))])
    r["payment_date"] = r["payment_date"] + pd.Timedelta(days=int(rng.integers(1, 11)))
    r["fraud_type"] = "duplicate"
    rows.append(r)

for _ in range(20):  # 2. bank change: a large payment goes to a new, never-seen bank account
    v = pick_vendor()
    rows.append({"vendor_id": v, "invoice_no": f"INV-{v[1:]}-F{len(rows):05d}", "payment_date": random_date(),
                 "amount": round(median[v] * rng.uniform(2.5, 5), 2),
                 "bank_account": f"50{rng.integers(10**9, 10**10 - 1)}",
                 "approver": str(rng.choice(approvers)), "fraud_type": "bank_change"})

for _ in range(20):  # 3. round amounts just below an approval limit (50,000 or 1,00,000)
    v = pick_vendor()
    rows.append({"vendor_id": v, "invoice_no": f"INV-{v[1:]}-F{len(rows):05d}", "payment_date": random_date(),
                 "amount": float(rng.choice([49000, 49500, 49900, 98000, 99000, 99500])),
                 "bank_account": account[v], "approver": str(rng.choice(approvers)),
                 "fraud_type": "round_threshold"})

for _ in range(15):  # 4. amount far above what this vendor normally gets (only ML can see this)
    v = pick_vendor()
    rows.append({"vendor_id": v, "invoice_no": f"INV-{v[1:]}-F{len(rows):05d}", "payment_date": random_date(),
                 "amount": round(median[v] * rng.uniform(8, 15), 2),
                 "bank_account": account[v], "approver": str(rng.choice(approvers)),
                 "fraud_type": "amount_outlier"})

df = pd.DataFrame(rows).sort_values("payment_date", kind="stable").reset_index(drop=True)
df.insert(0, "payment_id", [f"P{i:05d}" for i in range(1, len(df) + 1)])
df["is_fraud"] = (df["fraud_type"] != "").astype(int)
df["payment_date"] = df["payment_date"].dt.strftime("%Y-%m-%d")
df.drop(columns=["fraud_type", "is_fraud"]).to_csv("payments.csv", index=False)
df[["payment_id", "is_fraud", "fraud_type"]].to_csv("labels.csv", index=False)  # answer key, kept apart
print(f"payments.csv: {len(df)} payments, {int(df.is_fraud.sum())} seeded fraud (labels are in labels.csv)")