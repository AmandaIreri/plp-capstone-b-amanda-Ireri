# Data: source, licence and ethics

## Source, licence and date accessed

| Item | Detail |
|---|---|
| Dataset | PesaPap synthetic mobile-money data (users, transactions, acquisition spend) |
| Source | `data/generate_data.py`, written for this capstone as an extended version of the Week 5 PesaPap generator (seed 2026) |
| Licence | Original synthetic data created by the author; free to reuse with attribution. No third-party data and no real people |
| Date accessed / generated | 8 December 2026 |
| Extract date inside the data | 30 September 2026 (signups July 2025 to September 2026) |

Re-create the raw files with `python data/generate_data.py`; they are written to `data/raw/` and are not committed (about 6 MB).

## Tables, grain and fields used

| Raw file | Grain (one row is...) | Main fields | Rows (raw) |
|---|---|---|---|
| `users_raw.csv` | one signed-up user | `user_id`, `full_name`*, `phone_number`*, `signup_date`, `county`, `acquisition_channel` | 7,060 |
| `transactions_raw.csv` | one transaction | `txn_id`, `user_id`, `txn_date`, `product`, `amount` (KES), `status` | 60,619 |
| `acquisition_spend.csv` | one month and channel | `month`, `channel`, `spend_kes` | 75 |

\* personal fields, see below. Quality problems (duplicates, mixed date formats, inconsistent labels, missing and impossible values, orphan IDs, transactions before signup) were injected on purpose; the audit and the cleaning log are in `notebooks/01_cleaning.ipynb` and `reports/cleaning_log.csv`.

## Ethics and Privacy Statement

This statement applies the Kenya Data Protection Act 2019 principles of data minimisation, purpose limitation and security (course Section 3.23).

**Personal or sensitive fields.**
- `full_name`: directly identifies a person.
- `phone_number`: a direct identifier in mobile money; it can also reveal the network and, combined with transactions, a person's financial behaviour.
- `county` together with `signup_date` and spending patterns could re-identify an individual in a small group (an indirect identifier).
- Transaction history is financial information and is treated as sensitive.

**What was removed or pseudonymised** (all in `src/cleaning.py`):
- `full_name` is dropped and never used.
- `phone_number` is normalised and replaced by `user_key`, a salted SHA-256 hash (first 12 characters); the phone number and name are then dropped. The salt is read from the `PESAPAP_SALT` environment variable (a demo default is used here; a real project would keep the salt secret and out of the repository).
- Only the fields needed to answer the business questions are kept (data minimisation).

**Why published outputs cannot identify individuals.**
- Every chart, table and report in this repository is aggregated by channel, product, county or month. No row-level user or transaction data is committed: raw files, the clean data and the SQLite database are excluded by `.gitignore`.
- County results are only shown for counties with at least 300 signups, so no small group is exposed.
- RFM segments are reported as counts and shares, never as lists of users.
- The data is entirely synthetic: all names and numbers are fictitious, so there is no real person behind any record. The handling above is what would be required on real data.
