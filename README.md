# SENTINEL·LSNM — Severity-Aware Intrusion Detection (LSNM2024)

ML models → Flask REST API → Angular web app → Docker Compose → GitHub Actions CI/CD → GitHub Pages

**Student:** Urwa Kashaf · Roll 231984 · BSSE-7B
**Base paper:** Abu Al-Haija et al., *End-to-End Threat Hunting with a Novel Multiclass Dataset for
Intelligent Intrusion Detection*, TechRxiv, Aug 2025. doi:10.36227/techrxiv.175459955.56010835/v1

- GitHub repo: https://github.com/urwakashaf2002-beep/intrusion_detection_system
- GitHub Pages: https://urwakashaf2002-beep.github.io/intrusion_detection_system/

## What it does
| Step | Component | File |
|---|---|---|
| Dataset | 100,000 rows × 46 columns (44 features + `attack_type` + `label`) | `backend/prepare_dataset.py` → `data/LSNM2024_100K.csv` |
| Input contract | 44 features with FIXED data type and range, enforced by the API | `backend/feature_schema.py` |
| Benchmark | Paper models (DT, RF, LR, NB) vs NEW models (LightGBM, XGBoost, Extra Trees, HistGB) | `backend/train_model.py` |
| Novelty | CVSS v3.1 severity + MITRE ATT&CK + risk score + P1–P5 priority + TreeSHAP + playbook | `backend/severity.py`, `backend/app.py` |
| API | `/health` `/schema` `/metrics` `/severity` `/samples` `/predict` | `backend/app.py` |
| Website | Angular multi-page site: Home, Analyzer, Novelty, Models, Features, Research | `frontend/src/app/pages/` |
| Containers | One image per app (Flask, Angular) started together by Docker Compose | `backend/Dockerfile`, `frontend/Dockerfile`, `compose.yaml` |
| CI/CD | pytest + Angular build + Docker image build & smoke test + Pages deploy | `.github/workflows/` |

## Results (20,000-row test split)
See `docs/model_metrics.json` (generated). Deployed detector: **LightGBM** — 96.12 % accuracy,
98.36 % precision, 93.82 % recall, 96.04 % F1, 99.28 % ROC-AUC.

## Run locally (VS Code, project root)
Terminal 1 — backend
```powershell
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt      # first time only
python backend\app.py                        # http://127.0.0.1:5000
```
Terminal 2 — frontend
```powershell
cd frontend
npm install                                  # first time only
npm start                                    # http://localhost:4200 (proxy -> Flask)
```
Retrain (optional, ~6 min): `python backend\prepare_dataset.py` then `python backend\train_model.py`
Tests: `python -m pytest -q backend\tests` · test inputs: `docs/TEST_INPUTS.md`

## Run with Docker Compose (Lab 13)
Needs Docker Desktop running. From the project root:
```powershell
docker compose up --build      # builds both images and starts them (Ctrl+C stops)
docker compose up -d           # or start in the background
docker compose ps              # lsnm-backend (healthy) and lsnm-frontend, ports 5000 and 4200
docker compose down            # stop and remove the containers and network
```
- Angular: http://localhost:4200 · Flask API: http://localhost:5000/health
- The browser only talks to port 4200. The Angular dev server forwards `/api/*` to the
  `backend` service (`API_TARGET=http://backend:5000`), so the service name is resolved
  inside Docker's network, never by the browser.
- The backend image installs only runtime packages (`backend/requirements-docker.txt`) and
  copies the trained model bundle; datasets and training scripts stay out of the image.
- CI (`docker-build` job) builds both images on GitHub's runner, starts the stack and calls
  `/health` on port 5000 and `/api/health` on port 4200. This proves the images build and the
  services answer; it is not a deployment to a public server.

Pages: `/#/analyzer`, `/#/novelty`, `/#/models`, `/#/features`, `/#/research`
(hash URLs so refreshing a page works on GitHub Pages).

GitHub Pages hosts the static site. If Flask is running on the same PC, the Pages site also
calls it at `http://127.0.0.1:5000` (CORS enabled), otherwise it runs in offline/browse mode.

## Disclaimer
Research/teaching prototype only. Not a production intrusion-detection system.
