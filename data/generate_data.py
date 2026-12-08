"""PesaPap capstone data generator (synthetic, seed 2026).

Writes three raw CSV files into data/raw/:
  users_raw.csv, transactions_raw.csv, acquisition_spend.csv
Quality problems are injected on purpose so the cleaning step has real work to do.
All names and phone numbers are fictitious.
"""
import os
import numpy as np
import pandas as pd

SEED = 2026
rng = np.random.default_rng(SEED)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
os.makedirs(OUT, exist_ok=True)

N_USERS = 7000
SIGNUP_START, SIGNUP_END = pd.Timestamp("2025-07-01"), pd.Timestamp("2026-09-30")
DATA_END = pd.Timestamp("2026-09-30")          # extract date (users who signed up after 2026-06 have < 90 days of history)

CHANNELS = {  # share, P(activate), monthly survival, txns per active month, CAC (KES)
    "Referral":     (0.18, 0.88, 0.86, 3.4, 300),
    "Agent":        (0.20, 0.84, 0.82, 3.2, 500),
    "Organic":      (0.22, 0.78, 0.78, 2.9, 100),
    "Search":       (0.17, 0.72, 0.72, 2.8, 450),
    "Paid Social":  (0.23, 0.60, 0.58, 2.4, 380),
}
COUNTIES = {"Nairobi": 0.34, "Mombasa": 0.12, "Kisumu": 0.10, "Nakuru": 0.11, "Kiambu": 0.10,
            "Uasin Gishu": 0.07, "Machakos": 0.06, "Kakamega": 0.05, "Nyeri": 0.05}
COUNTY_AMT = {"Nairobi": 1.25, "Mombasa": 1.10, "Kisumu": 0.95, "Nakuru": 1.0, "Kiambu": 1.1,
              "Uasin Gishu": 0.95, "Machakos": 0.9, "Kakamega": 0.8, "Nyeri": 0.9}
PRODUCTS = {  # weight, lognormal mean of ln(amount), sigma
    "Send Money": (0.34, 6.9, 0.9), "Pay Bill": (0.20, 7.3, 0.8), "Buy Goods": (0.20, 6.2, 0.8),
    "Airtime": (0.18, 4.7, 0.5), "Withdraw Cash": (0.08, 7.6, 0.7)}

FIRST = ["Wanjiru", "Otieno", "Achieng", "Kamau", "Mwangi", "Akinyi", "Njeri", "Kipchoge", "Atieno", "Wafula",
         "Chebet", "Mutua", "Nduta", "Omondi", "Kerubo", "Barasa", "Wambui", "Kiplagat", "Auma", "Maina"]
LAST = ["Karanja", "Odhiambo", "Kimani", "Wekesa", "Njoroge", "Kiprop", "Ouma", "Muthoni", "Cheruiyot", "Onyango",
        "Gitau", "Lagat", "Waweru", "Adhiambo", "Kariuki", "Rotich", "Nyamweya", "Mbugua", "Koech", "Ndungu"]

# ---------------------------------------------------------------- users
names = list(CHANNELS)
shares = np.array([CHANNELS[c][0] for c in names]); shares /= shares.sum()
channel = rng.choice(names, N_USERS, p=shares)
days = (SIGNUP_END - SIGNUP_START).days + 1
# signups ramp up over the year
w = np.linspace(0.6, 1.4, days); w /= w.sum()
signup = SIGNUP_START + pd.to_timedelta(rng.choice(days, N_USERS, p=w), unit="D")
county = rng.choice(list(COUNTIES), N_USERS, p=np.array(list(COUNTIES.values())) / sum(COUNTIES.values()))
users = pd.DataFrame({
    "user_id": [f"U{i:05d}" for i in range(1, N_USERS + 1)],
    "full_name": [f"{rng.choice(FIRST)} {rng.choice(LAST)}" for _ in range(N_USERS)],
    "phone_number": ["2547" + "".join(map(str, rng.integers(0, 10, 8))) for _ in range(N_USERS)],
    "signup_date": signup, "county": county, "acquisition_channel": channel})

# ---------------------------------------------------------------- transactions
rows = []
tid = 0
prod_names = list(PRODUCTS)
prod_p = np.array([PRODUCTS[p][0] for p in prod_names]); prod_p /= prod_p.sum()
for u in users.itertuples():
    _, p_act, surv, freq, _ = CHANNELS[u.acquisition_channel]
    if rng.random() > p_act:
        continue
    engaged = rng.random() < (0.55 if u.acquisition_channel in ("Referral", "Agent") else 0.40)
    s = min(surv + (0.08 if engaged else -0.08), 0.95)
    months = rng.geometric(1 - s)              # number of active months, >= 1
    for k in range(months):
        n = rng.poisson(freq * (1.35 if (engaged and k == 0) else 1.0)) + (1 if k == 0 else 0)
        for _ in range(n):
            if k == 0:
                off = int(rng.integers(0, 4 if engaged else 15))
            else:
                off = 30 * k + int(rng.integers(0, 30))
            d = u.signup_date + pd.Timedelta(days=off)
            if d > DATA_END:
                continue
            p = rng.choice(prod_names, p=prod_p)
            _, mu, sg = PRODUCTS[p]
            amt = float(np.round(rng.lognormal(mu, sg) * COUNTY_AMT[u.county] / 10) * 10)
            tid += 1
            rows.append((f"T{tid:06d}", u.user_id, d, p, max(amt, 20.0),
                         "success" if rng.random() > 0.035 else "failed"))
txns = pd.DataFrame(rows, columns=["txn_id", "user_id", "txn_date", "product", "amount", "status"])

# ---------------------------------------------------------------- acquisition spend
su = users.assign(month=users.signup_date.dt.to_period("M").astype(str))
cnt = su.groupby(["month", "acquisition_channel"]).size().reset_index(name="signups")
cnt["spend_kes"] = [int(round(r.signups * CHANNELS[r.acquisition_channel][4] * rng.uniform(0.9, 1.1), -2))
                    for r in cnt.itertuples()]
spend = cnt.rename(columns={"acquisition_channel": "channel"})[["month", "channel", "spend_kes"]]

# ================================================================ inject problems
# users
u = users.copy()
u["signup_date"] = u["signup_date"].dt.strftime("%Y-%m-%d")
slash = rng.choice(len(u), int(0.04 * len(u)), replace=False)
u.loc[slash, "signup_date"] = pd.to_datetime(u.loc[slash, "signup_date"]).dt.strftime("%Y/%m/%d")
u.loc[rng.choice(len(u), 12, replace=False), "signup_date"] = "2027-03-15"          # impossible future dates
v = rng.choice(len(u), int(0.05 * len(u)), replace=False)
u.loc[v, "county"] = u.loc[v, "county"].str.upper()
v = rng.choice(len(u), int(0.04 * len(u)), replace=False)
u.loc[v, "county"] = u.loc[v, "county"].str.lower() + " "
u.loc[rng.choice(len(u), int(0.03 * len(u)), replace=False), "county"] = np.nan
v = rng.choice(len(u), int(0.05 * len(u)), replace=False)
u.loc[v, "acquisition_channel"] = u.loc[v, "acquisition_channel"].str.lower()
v = rng.choice(len(u), int(0.03 * len(u)), replace=False)
u.loc[v, "acquisition_channel"] = u.loc[v, "acquisition_channel"].str.replace(" ", "-") + " "
u.loc[rng.choice(len(u), 45, replace=False), "acquisition_channel"] = np.nan
v = rng.choice(len(u), int(0.04 * len(u)), replace=False)
u.loc[v, "phone_number"] = "+" + u.loc[v, "phone_number"]
u.loc[rng.choice(len(u), 25, replace=False), "phone_number"] = "07123"                # malformed
u = pd.concat([u, u.sample(60, random_state=1)], ignore_index=True)                  # duplicate users

# transactions
t = txns.copy()
t["txn_date"] = t["txn_date"].dt.strftime("%Y-%m-%d")
t["amount"] = t["amount"].astype(object)
t.loc[rng.choice(len(t), int(0.02 * len(t)), replace=False), "amount"] = np.nan
t.loc[rng.choice(len(t), 40, replace=False), "amount"] = "N/A"
v = rng.choice(len(t), 120, replace=False)
t.loc[v, "amount"] = [f"{float(a):,.0f}" if str(a) not in ("nan", "N/A") else a for a in t.loc[v, "amount"]]
v = rng.choice(len(t), int(0.06 * len(t)), replace=False)
t.loc[v, "product"] = t.loc[v, "product"].str.lower()
v = rng.choice(len(t), int(0.03 * len(t)), replace=False)
t.loc[v, "product"] = " " + t.loc[v, "product"].str.upper()
v = rng.choice(len(t), int(0.05 * len(t)), replace=False)
t.loc[v, "status"] = t.loc[v, "status"].str.upper()
pre = rng.choice(len(t), 700, replace=False)                                           # dated before signup
sd = users.set_index("user_id")["signup_date"]
t.loc[pre, "txn_date"] = [(sd[uid] - pd.Timedelta(days=int(k))).strftime("%Y-%m-%d")
                          for uid, k in zip(t.loc[pre, "user_id"], rng.integers(1, 40, 700))]
slash = rng.choice(len(t), int(0.03 * len(t)), replace=False)
t.loc[slash, "txn_date"] = pd.to_datetime(t.loc[slash, "txn_date"]).dt.strftime("%d/%m/%Y")
big = rng.choice(len(t), 12, replace=False)
t.loc[big, "amount"] = 500000
orph = rng.choice(len(t), 35, replace=False)
t.loc[orph, "user_id"] = [f"U{i}" for i in rng.integers(90000, 99999, 35)]
t = pd.concat([t, t.sample(180, random_state=2)], ignore_index=True)                  # duplicate rows
t = t.sample(frac=1, random_state=3).reset_index(drop=True)

u.to_csv(os.path.join(OUT, "users_raw.csv"), index=False)
t.to_csv(os.path.join(OUT, "transactions_raw.csv"), index=False)
spend.to_csv(os.path.join(OUT, "acquisition_spend.csv"), index=False)
print(f"users_raw {len(u):,} rows | transactions_raw {len(t):,} rows | acquisition_spend {len(spend)} rows")
