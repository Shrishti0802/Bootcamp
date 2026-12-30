import pandas as pd

p = pd.read_csv("payments.csv", parse_dates=["payment_date"], dtype={"bank_account": str})
lab = pd.read_csv("labels.csv").fillna("")
d = p.merge(lab, on="payment_id")
d["vendor_median"] = d.groupby("vendor_id")["amount"].transform("median")
d["ratio"] = d["amount"] / d["vendor_median"]
d["is_round"] = ((d["amount"] % 1000 == 0) & (d["amount"] >= 10000)).astype(int) * 100
d["type"] = d["fraud_type"].replace("", "normal")
print(f"{len(d)} payments, {int(d.is_fraud.sum())} seeded fraud ({d.is_fraud.mean():.1%})\n")
g = d.groupby("type").agg(count=("amount", "size"), median_amount=("amount", "median"),
                          median_x_vendor_median=("ratio", "median"), pct_round_1000=("is_round", "mean"))
print(g.round(2).to_string())
print("\nrows that share vendor + invoice number with another row:",
      int(d.duplicated(["vendor_id", "invoice_no"], keep=False).sum()))
print("vendors that use more than one bank account:", int((d.groupby("vendor_id")["bank_account"].nunique() > 1).sum()))