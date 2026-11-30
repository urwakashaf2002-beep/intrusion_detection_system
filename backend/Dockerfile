# ---- SENTINEL-LSNM backend: Flask REST API + trained ML models ----
# Same Python version used on the laptop and in CI
FROM python:3.12-slim

# LightGBM needs the OpenMP runtime (libgomp1), which the slim image does not include
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install packages first so this slow layer is cached when only code changes.
# requirements-docker.txt = runtime packages only (no xgboost/pytest)
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# Copy only what the API needs at run time (no datasets, no training scripts)
COPY app.py feature_schema.py severity.py ./
COPY models/model_bundle.joblib models/

# Listen on all interfaces inside the container so port 5000 can be published
ENV FLASK_HOST=0.0.0.0 \
    FLASK_PORT=5000 \
    PYTHONUNBUFFERED=1

EXPOSE 5000
CMD ["python", "app.py"]
