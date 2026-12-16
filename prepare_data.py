"""Rebuild the two cleaned data files from the untouched raw downloads.

Run from the repository root:   python scripts/prepare_data.py
Needs pandas. The USSC CSV is about 1.3 GB unzipped, so it is streamed row by row.
"""
import csv, io, zipfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "cleaned"
CLEAN.mkdir(parents=True, exist_ok=True)
SEED, N = 42, 1000

# ---------------- Regression: USSC FY2023 ----------------
csv.field_size_limit(10 ** 9)
keep = ["USSCIDN", "SENTTOT", "XFOLSOR", "XCRHISSR", "AGE", "TOTPRISN"]
with zipfile.ZipFile(RAW / "opafy23nid_csv.zip") as z:
    name = [m for m in z.namelist() if m.lower().endswith(".csv")][0]
    with z.open(name) as fh:
        reader = csv.reader(io.TextIOWrapper(fh, encoding="latin-1", newline=""))
        header = next(reader)
        pos = [header.index(c) for c in keep]
        rows = [[r[i] for i in pos] for r in reader]
u = pd.DataFrame(rows, columns=keep).apply(pd.to_numeric, errors="coerce")
log = [("USSC rows in raw file", len(u))]
u = u[u.SENTTOT.notna()];            log.append(("after dropping missing SENTTOT (no prison term / not determinable)", len(u)))
u = u.dropna(subset=["XFOLSOR", "XCRHISSR", "AGE"]);  log.append(("after dropping missing XFOLSOR, XCRHISSR or AGE", len(u)))
for code in (9996, 9997, 9998):      # life, prison with no term stated, death
    log.append((f"   of which TOTPRISN = {code}", int((u.TOTPRISN == code).sum())))
u = u[~u.TOTPRISN.isin([9996, 9997, 9998])]
log.append(("after dropping life, unstated-term and death sentences", len(u)))
s = u[["USSCIDN", "SENTTOT", "XFOLSOR", "XCRHISSR", "AGE"]].sample(n=N, random_state=SEED).copy()
for c in ["USSCIDN", "XFOLSOR", "XCRHISSR", "AGE"]:
    s[c] = s[c].astype(int)
s.to_csv(CLEAN / "sentencing_clean.csv", index=False)
log.append((f"random sample, seed {SEED}", len(s)))

# ---------------- Classification: NIJ ----------------
n = pd.read_csv(RAW / "nij-challenge2021_full_dataset.csv", dtype=str)
log.append(("NIJ rows in raw file", len(n)))
t = n.sample(n=N, random_state=SEED)
count = lambda col: t[col].str.split().str[0].astype(int)      # "10 or more" -> 10
age = ["18-22", "23-27", "28-32", "33-37", "38-42", "43-47", "48 or older"]
edu = ["Less than HS diploma", "High School Diploma", "At least some college"]
pri = ["Less than 1 year", "1-2 years", "Greater than 2 to 3 years", "More than 3 years"]
out = pd.DataFrame({
    "ID": t.ID.astype(int),
    "Recidivism_Within_3years": t.Recidivism_Within_3years.map({"No": 0, "Yes": 1}),
    "Prior_Arrest_Episodes_Felony": count("Prior_Arrest_Episodes_Felony"),
    "Prior_Arrest_Episodes_Misd": count("Prior_Arrest_Episodes_Misd"),
    "Prior_Conviction_Episodes_Felony": count("Prior_Conviction_Episodes_Felony"),
    "Age_Group": t.Age_at_Release.map({v: i + 1 for i, v in enumerate(age)}),
    "Education_Score": t.Education_Level.map({v: i + 1 for i, v in enumerate(edu)}),
    "Prison_Years_Score": t.Prison_Years.map({v: i for i, v in enumerate(pri)}),
    "Age_at_Release": t.Age_at_Release,
    "Education_Level": t.Education_Level,
    "Prison_Years": t.Prison_Years,
})
assert not out.isna().any().any(), "unmapped or missing value"
out.to_csv(CLEAN / "recidivism_clean.csv", index=False)
log.append((f"random sample, seed {SEED}", len(out)))
for step, k in log:
    print(f"{k:>7,}  {step}")
