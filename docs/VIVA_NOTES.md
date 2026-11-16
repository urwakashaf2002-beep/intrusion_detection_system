# Viva / Lab Notes — SENTINEL·LSNM

## 1. One-minute pitch
"The base paper (Abu Al-Haija et al., 2025) built the LSNM2024 dataset and showed ML models can detect
and name 15 attack types. But it treats every detection the same. My contribution is **severity-aware,
explainable risk triage**: every packet gets a CVSS v3.1 severity, a MITRE ATT&CK technique, a 0–100
risk score (likelihood × impact), a P1–P5 priority with a response playbook, and a TreeSHAP explanation —
behind a fixed, validated 44-feature input contract, served by a Flask API and an Angular website."

## 2. Checklist vs. sir's 5 points
| # | Requirement | Where / proof |
|---|---|---|
| 1 | Base paper implemented, benchmark models | `backend/train_model.py`; paper models DT/RF/LR/NB re-run + new LightGBM/XGBoost/ExtraTrees/HistGB; metrics in `docs/model_metrics.json`, website "Models" section |
| 2 | Frontend + backend run locally, on GitHub | `backend/app.py`, `frontend/`; repo link in README |
| 3 | Frontend on GitHub Pages | `.github/workflows/pages.yml` → Pages URL |
| 4 | Novelty identified + progress | `backend/severity.py`, `/predict` response, website "Novelty" + Analyzer result panel |
| 5 | Literature + citations | 16 references in website "Research" section and `NOVELTY.txt` |

## 3. Sir's earlier questions — what was asked and what was done
**Q: Why 44 features when the dataset has 46?**
The CSV has 46 columns: 44 input features + 2 TARGET columns (`attack_type` = name of attack, `label` = 0/1).
Targets are what we predict; giving them as inputs = data leakage (the model would just copy the answer).
So 46 − 2 = 44. No real feature was removed. Shown on the website in the "Features" section (46 − 2 = 44).

**Q: Ranges shown in the frontend must be defined in the backend.**
Done. `backend/feature_schema.py` hard-codes for all 44 features: data type, unit, allowed min–max (or
allowed code list), observed range, typical p1–p99 range, description. The backend serves it at
`GET /schema` and enforces it on `POST /predict` (HTTP 400 with the field name and reason). The Angular
form is generated from this schema, so the frontend shows exactly the backend ranges, e.g.
**DNS query length (0 – 253) · integer · characters**.

**Q: How were ranges chosen?** Protocol limits where they exist (ports 0–65535, TTL 0–255, DNS name ≤ 253,
IPv4 length ≤ 65535, window ≤ 65535×2¹⁴), otherwise slightly above the max seen in the 150K source.
All 150,000 real rows pass validation (checked by script). Values inside the allowed range but outside the
1st–99th percentile are accepted but return a *warning* (model saw few such packets).

**Data types:** 17 binary (0/1 flags), 19 integer (lengths, ports, counts, TTL, protocol_code), 1 decimal (payload_ratio 0–1),
7 categorical codes (ip_flags, ip_dscp, ip_version, icmp_type, http_method_code, dns_query_type_code,
ethernet_type_code). (Counts are also shown live as filter chips in the Features section.)

## 4. Likely viva questions
**Dataset**
- *Why 100K?* Course rule (≤ 100K rows, ≥ 35 features). Built from the 150K ML-ready file by
  `prepare_dataset.py`: rare classes (DDOS-ICMP 102, MITM 70, DDOS-RAWIP 56, DDOS-UDP 6) kept fully,
  others stratified, seed 42. Benign/Attack ≈ 50/50.
- *Split?* 80/20 stratified by `attack_type`, random_state 42 → 80,000 train / 20,000 test.
- *Constant feature?* `dns_query_type_code` is always 0 (zero variance). Kept so input matches the
  published dataset; tree models simply ignore it.

**Models**
- *Which new models?* LightGBM, XGBoost, Extra Trees, HistGradientBoosting — none are in the paper
  (paper: NB, LR, RF, DT, FNN, MLP, SCNN, DCNN).
- *Why LightGBM deployed?* Best binary F1 (96.04) and precision (98.36 %), fast (~µs per packet), and it
  computes exact TreeSHAP natively (`pred_contrib=True`) → explanations with no extra library.
- *What is gradient boosting?* Trees added one by one; each new tree fits the errors (gradients) of the
  previous ensemble. LightGBM grows trees leaf-wise with histogram binning → fast.
- *Why are we below the paper's 99.9 %?* Different data: we use the 100K ML-ready subset with 44 packet
  features; paper used its own full preprocessing. Same-data comparison is fair: our new models beat the
  paper's models re-run on our data (RF F1 94.46 → LightGBM 96.04).
- *Precision vs recall?* Precision = of packets flagged as attack, how many really are (few false
  alarms). Recall = of real attacks, how many we caught. F1 = harmonic mean. ROC-AUC = ranking quality
  over all thresholds.
- *Why did LR / NB perform poorly?* Features are non-linear, skewed, with interactions (flags × ports);
  linear / independence assumptions fail. Trees handle this naturally.
- *Multiclass weak classes?* DDOS-UDP (≈1 test row), DDOS-RAWIP — too few samples. Reported honestly in
  per-class F1 chart.

**Novelty**
- *What is CVSS?* Common Vulnerability Scoring System v3.1 (FIRST). Base score 0–10 from 8 metrics:
  Attack Vector, Attack Complexity, Privileges Required, User Interaction, Scope, Confidentiality,
  Integrity, Availability. Ratings: 0.1–3.9 Low, 4–6.9 Medium, 7–8.9 High, 9–10 Critical.
- *Did you type the scores?* No — we write the vector, and `cvss31_base()` computes the score using the
  official formula (tests check it against known values: 9.8, 7.5, 6.1, 5.3).
- *Example:* RCE = AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H = 9.8 Critical. XSS needs a user to click
  (UI:R) and runs in the browser (S:C) with low impact → 6.1 Medium.
- *Risk formula?* R = 100 × P(attack) × E[CVSS | attack] / 10. P(attack) from the binary detector
  (likelihood); E[CVSS] = Σ P(type k) × CVSS_k over attack types (impact). Likelihood × impact is the
  NIST SP 800-30 risk model. Bands: ≥75 P1, ≥50 P2, ≥25 P3, ≥5 P4, else P5.
- *Why expected CVSS and not just top class?* If the model is 55 % SQLi / 45 % Port-scan, the risk
  reflects that uncertainty instead of jumping fully to one severity.
- *What is SHAP?* Shapley values from game theory: each feature's fair contribution to moving the
  prediction from the average. Red bars push toward attack, green toward benign.
- *What is MITRE ATT&CK?* A public knowledge base of attacker tactics/techniques; IDs like T1190
  (Exploit Public-Facing App) let SOC tools speak a common language.
- *Limitations?* CVSS vectors are my assessment (documented with reasons), probabilities not calibrated,
  packet-only features, rare classes.

**Engineering**
- *Endpoints?* GET /health, /schema, /metrics, /severity, /samples; POST /predict.
- *How does validation work?* `feature_schema.validate()` checks missing/unknown fields, numeric,
  whole-number for integer/binary/categorical, 0/1 for binary, allowed codes, min–max; returns all
  errors at once.
- *Why does Pages not predict?* Pages serves static files only — no Python. The site loads static copies
  of schema/metrics and, if Flask runs on the same PC, calls `http://127.0.0.1:5000` (CORS enabled).
- *CI/CD?* `ci.yml` installs pinned deps, runs pytest, builds Angular; `pages.yml` builds with the repo
  base-href and deploys to GitHub Pages on every push to main.
- *Tests?* `python -m pytest -q backend/tests` — API, validation of 9 bad inputs, every sample packet
  classified correctly, CVSS reference values, priority boundaries, frontend/backend schema sync.

## 5. Demo script (3 minutes)
1. Open site → hero stats → "API ONLINE" pill.
2. Analyzer → click **Benign** → ✔ BENIGN, low risk, P5.
3. Click **Remote-Code-Execution** → ⚠ ATTACK, CVSS 9.8, high risk, P1, SHAP bars, playbook.
4. Click **Port-Scanning** → Medium severity → triage queue sorts RCE above Port-Scan (the novelty).
5. Type `300` into DNS query length → red "range 0 – 253" error; backend also rejects it (HTTP 400).
6. Features section → 46 − 2 = 44, full dictionary with types and ranges.
7. Models section → paper vs NEW models table. Research section → citations.
