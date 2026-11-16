"""Build the 100K-row working dataset required by the course brief.

Source : LSNM2024_150K_ML_ready.csv  (150,000 rows x 46 columns, ML-ready
         subset of the LSNM2024 dataset, Abu Al-Haija et al., 2025)
Output : data/LSNM2024_100K.csv      (100,000 rows x 46 columns)

How the 100K rows are chosen (deterministic, random_state = 42):
  * Rare attack classes (< 1,000 rows: DDOS-ICMP, MITM-ARP-Spoofing,
    DDOS-RAWIP, DDOS-UDP) are kept COMPLETELY, so no attack type disappears.
  * All other classes are sampled proportionally (stratified) to fill the
    remaining rows. Benign : Attack stays ~50 : 50.

46 columns = 44 input features + 2 target columns (attack_type, label).
The 2 target columns are never given to the model as inputs.

Run from the project root:   python backend/prepare_dataset.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SOURCE_CANDIDATES = [ROOT / "data" / "LSNM2024_150K_ML_ready.csv",
                     ROOT / "LSNM2024_150K_ML_ready.csv"]
OUT = ROOT / "data" / "LSNM2024_100K.csv"
TARGET_ROWS = 100_000
RARE_LIMIT = 1_000
SEED = 42


def main() -> None:
    source = next((p for p in SOURCE_CANDIDATES if p.exists()), None)
    if source is None:
        raise FileNotFoundError("LSNM2024_150K_ML_ready.csv not found")
    df = pd.read_csv(source)
    print("Source:", source.name, df.shape)

    counts = df["attack_type"].value_counts()
    rare = counts[counts < RARE_LIMIT].index
    keep = df[df["attack_type"].isin(rare)]
    rest = df[~df["attack_type"].isin(rare)]

    frac = (TARGET_ROWS - len(keep)) / len(rest)
    sampled = (rest.groupby("attack_type", group_keys=False)
                   .sample(frac=frac, random_state=SEED))
    # Fix rounding so the total is exactly TARGET_ROWS
    short = TARGET_ROWS - len(keep) - len(sampled)
    if short > 0:
        extra = rest.drop(sampled.index).sample(short, random_state=SEED)
        sampled = pd.concat([sampled, extra])
    elif short < 0:
        sampled = sampled.sample(len(sampled) + short, random_state=SEED)

    out = (pd.concat([keep, sampled])
             .sample(frac=1, random_state=SEED)
             .reset_index(drop=True))
    OUT.parent.mkdir(exist_ok=True)
    out.to_csv(OUT, index=False)
    print("Saved:", OUT, out.shape)
    print(out["attack_type"].value_counts().to_string())
    print("label balance:", out["label"].value_counts().to_dict())


if __name__ == "__main__":
    main()
