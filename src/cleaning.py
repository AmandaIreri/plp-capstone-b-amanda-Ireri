"""Reusable cleaning pipeline for the PesaPap capstone.

    clean_users, clean_txns, log = clean_data(users_raw, txns_raw)

Every rule is coded here (no manual edits). `log` is a DataFrame with one row per
step: what was wrong, which quality dimension it breaks, how many rows were
affected, what was done and why.
"""
import hashlib
import os
import sqlite3

import numpy as np
import pandas as pd

DATA_END = pd.Timestamp("2026-09-30")       # date of the data extract
LAUNCH = pd.Timestamp("2025-07-01")         # first possible signup (product launch)
AMOUNT_LIMIT = 250_000                      # assumed single-transaction limit (KES)
CHANNELS = {"referral": "Referral", "agent": "Agent", "organic": "Organic",
            "search": "Search", "paid social": "Paid Social"}
SALT = os.environ.get("PESAPAP_SALT", "plp-capstone-demo-salt")


def _parse_dates(s: pd.Series) -> pd.Series:
    """Parse the three formats found in the raw files: YYYY-MM-DD, YYYY/MM/DD and DD/MM/YYYY."""
    s = s.astype(str).str.strip()
    out = pd.to_datetime(s.where(s.str.match(r"^\d{4}-\d{2}-\d{2}$")), format="%Y-%m-%d", errors="coerce")
    m = s.str.match(r"^\d{4}/\d{2}/\d{2}$")
    out[m] = pd.to_datetime(s[m], format="%Y/%m/%d", errors="coerce")
    m = s.str.match(r"^\d{2}/\d{2}/\d{4}$")
    out[m] = pd.to_datetime(s[m], format="%d/%m/%Y", errors="coerce")
    return out


def _pseudonym(phone: str) -> str:
    return hashlib.sha256((SALT + phone).encode()).hexdigest()[:12]


def clean_data(users_raw: pd.DataFrame, txns_raw: pd.DataFrame):
    """Clean the raw users and transactions tables.

    Returns (clean_users, clean_txns, log). Personal fields (name, phone number) are
    removed; a salted-hash `user_key` replaces the phone number.
    """
    log = []

    def note(step, table, issue, dim, n, action, why):
        log.append({"step": step, "table": table, "issue": issue, "dimension": dim,
                    "rows_affected": int(n), "action": action, "justification": why})

    u, t = users_raw.copy(), txns_raw.copy()

    # ------------------------------------------------------------ users
    for c in ["user_id", "county", "acquisition_channel", "phone_number"]:
        u[c] = u[c].astype("string").str.strip()
    n = u.duplicated().sum()
    u = u.drop_duplicates("user_id")
    note(1, "users", "duplicate user rows", "Uniqueness", n, "dropped repeats of the same user_id",
         "one row per user is the table grain; exact copies add nothing")

    ch = u["acquisition_channel"].str.lower().str.replace("-", " ", regex=False)
    changed = (ch.map(CHANNELS).fillna("Unknown") != u["acquisition_channel"].fillna("Unknown")).sum()
    u["acquisition_channel"] = ch.map(CHANNELS).fillna("Unknown")
    note(2, "users", "channel spelled in several ways (case, hyphen, trailing space)", "Consistency", changed,
         "mapped to five standard names; missing set to 'Unknown'", "channel is the main grouping field, variants split groups")

    n = u["county"].isna().sum()
    changed = (u["county"].str.title() != u["county"]).sum() - n
    u["county"] = u["county"].str.title().fillna("Unknown")
    note(3, "users", "county in upper/lower case; blank values", "Consistency / Completeness", changed + n,
         "title-cased; blanks set to 'Unknown'", "keeps these users in totals instead of silently dropping them")

    u["signup_date"] = _parse_dates(u["signup_date"])
    bad = u["signup_date"] > DATA_END
    u.loc[bad, "signup_date"] = pd.NaT
    note(4, "users", "signup dates in the future (after the extract date) or unreadable", "Validity", bad.sum(),
         "set to missing, then estimated from the user's first transaction (step 12); dropped if none",
         "an account cannot be created after the data was extracted")

    digits = u["phone_number"].str.replace(r"\D", "", regex=True)
    u["phone_valid"] = digits.str.match(r"^254\d{9}$")
    u["user_key"] = [_pseudonym(d) for d in digits]
    note(5, "users", "phone numbers with a '+' prefix or too short", "Validity", (~u["phone_valid"]).sum(),
         "normalised digits; flagged `phone_valid`; replaced by salted-hash `user_key`; name and phone dropped",
         "personal data is not needed for analysis (Kenya Data Protection Act 2019: data minimisation)")
    u = u.drop(columns=["full_name", "phone_number"])

    # ------------------------------------------------------------ transactions
    for c in ["txn_id", "user_id", "product", "status"]:
        t[c] = t[c].astype("string").str.strip()
    n = t.duplicated("txn_id").sum()
    t = t.drop_duplicates("txn_id")
    note(6, "transactions", "duplicate transaction rows", "Uniqueness", n, "kept the first row per txn_id",
         "double-counting would inflate volume and value")

    t["txn_date"] = _parse_dates(t["txn_date"])
    note(7, "transactions", "dates in three formats (YYYY-MM-DD, YYYY/MM/DD, DD/MM/YYYY)", "Consistency",
         (t["txn_date"].dt.strftime("%Y-%m-%d") != txns_raw.drop_duplicates("txn_id")["txn_date"].astype(str).str.strip().values).sum(),
         "parsed each pattern explicitly into one date type", "DD/MM and MM/DD are ambiguous, so each format is parsed by its own pattern")

    changed = (t["product"].str.title() != t["product"]).sum()
    t["product"] = t["product"].str.title()
    note(8, "transactions", "product in lower/upper case or with spaces", "Consistency", changed,
         "stripped and title-cased", "one product must have one label")
    t["status"] = t["status"].str.lower()

    raw_amt = t["amount"].astype("string").str.replace(",", "", regex=False)
    t["amount"] = pd.to_numeric(raw_amt, errors="coerce")
    n = t["amount"].isna().sum()
    t["amount_missing"] = t["amount"].isna()
    note(9, "transactions", "amount blank, 'N/A' or text with thousands commas", "Completeness / Validity", n,
         "removed commas and converted to numbers; unreadable amounts left missing and flagged `amount_missing`",
         "filling in a money value would invent revenue; value KPIs use only known amounts")

    over = t["amount"] > AMOUNT_LIMIT
    t.loc[over, "amount"] = np.nan
    t.loc[over, "amount_missing"] = True
    note(10, "transactions", f"amounts above the KES {AMOUNT_LIMIT:,} single-transaction limit", "Accuracy", over.sum(),
         "set to missing and flagged", "values over the product limit cannot be real; to be verified at source")

    t["amount"] = t["amount"].astype(float)
    lg = np.log(t["amount"].where(t["amount"] > 0))
    q1, q3 = lg.groupby(t["product"]).transform(lambda x: x.quantile(.25)), lg.groupby(t["product"]).transform(lambda x: x.quantile(.75))
    t["is_outlier_iqr"] = (lg > q3 + 1.5 * (q3 - q1)) | (lg < q1 - 1.5 * (q3 - q1))
    note(11, "transactions", "unusually large or small amounts within a product (IQR rule on log amount)", "Accuracy",
         t["is_outlier_iqr"].sum(), "flagged `is_outlier_iqr`, kept", "plausible spread of real spending; removing would bias value down")

    # estimate bad signup dates from the first transaction
    first = t[t["txn_date"] >= LAUNCH].groupby("user_id")["txn_date"].min()
    miss = u["signup_date"].isna()
    u.loc[miss, "signup_date"] = u.loc[miss, "user_id"].map(first)
    u["signup_estimated"] = miss & u["signup_date"].notna()
    dropped = u["signup_date"].isna().sum()
    u = u[u["signup_date"].notna()]
    note(12, "users", "signup date estimated from first transaction", "Validity", u["signup_estimated"].sum(),
         f"flagged `signup_estimated`; {dropped} users with no usable date dropped", "keeps real customers; the estimate is an upper bound on signup date")

    ok = t["user_id"].isin(u["user_id"])
    note(13, "transactions", "transactions whose user_id is not in users (orphans)", "Consistency", (~ok).sum(),
         "dropped", "no signup date or channel, so they cannot be attributed")
    t = t[ok]

    pre = (t["txn_date"] < t["user_id"].map(u.set_index("user_id")["signup_date"])) | (t["txn_date"] < LAUNCH)
    note(14, "transactions", "transactions dated before the user's signup date (or before launch)", "Accuracy / Timeliness", pre.sum(),
         "dropped", "a user cannot transact before the account exists; most likely a date-entry error")
    t = t[~pre]

    t = t[t["txn_date"].notna() & (t["txn_date"] <= DATA_END)].reset_index(drop=True)
    u = u.reset_index(drop=True)
    u["signup_month"] = u["signup_date"].dt.to_period("M").astype(str)
    t["txn_month"] = t["txn_date"].dt.to_period("M").astype(str)
    for d in (u, t):
        for c in d.columns:
            if str(d[c].dtype) in ("string", "boolean"):
                d[c] = d[c].astype(object if str(d[c].dtype) == "string" else bool)
    return u, t, pd.DataFrame(log)


def load_to_sqlite(users, txns, spend, path):
    """Write the clean tables to SQLite with primary and foreign keys."""
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE users (user_id TEXT PRIMARY KEY, user_key TEXT, signup_date TEXT, county TEXT,
            acquisition_channel TEXT, phone_valid INTEGER, signup_estimated INTEGER, signup_month TEXT);
        CREATE TABLE transactions (txn_id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(user_id),
            txn_date TEXT, product TEXT, amount REAL, status TEXT, amount_missing INTEGER,
            is_outlier_iqr INTEGER, txn_month TEXT);
        CREATE TABLE acquisition_spend (month TEXT, channel TEXT, spend_kes REAL, PRIMARY KEY (month, channel));
    """)
    u, t = users.copy(), txns.copy()
    for d, c in ((u, "signup_date"), (t, "txn_date")):
        d[c] = d[c].dt.strftime("%Y-%m-%d")
    cols_u = ["user_id", "user_key", "signup_date", "county", "acquisition_channel", "phone_valid", "signup_estimated", "signup_month"]
    cols_t = ["txn_id", "user_id", "txn_date", "product", "amount", "status", "amount_missing", "is_outlier_iqr", "txn_month"]
    u[cols_u].astype(object).where(u[cols_u].notna(), None).to_sql("users", con, if_exists="append", index=False)
    t[cols_t].astype(object).where(t[cols_t].notna(), None).to_sql("transactions", con, if_exists="append", index=False)
    spend.to_sql("acquisition_spend", con, if_exists="append", index=False)
    con.commit()
    return con
