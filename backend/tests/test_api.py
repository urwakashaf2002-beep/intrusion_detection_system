import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app import app, FEATURES, ATTACK_CLASSES  # noqa: E402
import feature_schema as fs  # noqa: E402
import severity  # noqa: E402

PAYLOAD = json.loads((ROOT / "backend/test_payload.json").read_text(encoding="utf-8"))
client = app.test_client()


def post(p):
    return client.post("/predict", json=p)


# ------------------------------------------------------------------ basics
def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["features"] == len(FEATURES) == 44


def test_schema_explains_46_vs_44():
    s = client.get("/schema").get_json()
    assert s["feature_count"] == 44 and s["csv_columns"] == 46
    assert {c["name"] for c in s["removed_columns"]} == {"attack_type", "label"}
    for f in s["features"]:
        assert f["dtype"] in {"binary", "integer", "decimal", "categorical"}
        assert f["min"] <= f["max"] and f["unit"] and f["description"]


def test_predict_valid_has_novelty_fields():
    r = post(PAYLOAD)
    assert r.status_code == 200, r.get_json()
    body = r.get_json()
    for key in ("prediction", "attack_type", "severity", "risk", "actions", "explanation"):
        assert key in body
    assert 0 <= body["risk"]["risk_score"] <= 100
    assert body["risk"]["priority"]["code"] in {"P1", "P2", "P3", "P4", "P5"}


def test_every_sample_packet_is_classified_correctly():
    for s in client.get("/samples").get_json():
        body = post(s["values"]).get_json()
        assert body["prediction"] == s["true_label"], s["name"]


# -------------------------------------------------------------- validation
def test_missing_feature():
    p = dict(PAYLOAD)
    p.pop(FEATURES[0])
    assert post(p).status_code == 400


def test_unknown_feature():
    assert post(dict(PAYLOAD, hacker_field=1)).status_code == 400


def test_invalid_json():
    r = client.post("/predict", data="not-json", content_type="application/json")
    assert r.status_code == 400


@pytest.mark.parametrize("field,value", [
    ("dns_query_length", 254),       # > 253 (DNS limit)
    ("tcp_dst_port", 70000),         # > 65535
    ("ip_ttl", -1),                  # < 0
    ("payload_ratio", 1.5),          # > 1.0
    ("tcp_syn", 2),                  # binary must be 0/1
    ("frame_length", 100.5),         # integer must be whole
    ("ip_version", 5),               # categorical: not in {0,4,6}
    ("info_length", "abc"),          # not a number
    ("is_tcp", True),                # bool is not accepted as number
])
def test_out_of_range_rejected(field, value):
    r = post(dict(PAYLOAD, **{field: value}))
    assert r.status_code == 400
    assert any(d["field"] == field for d in r.get_json()["details"])


def test_atypical_value_gives_warning_not_error():
    r = post(dict(PAYLOAD, dns_query_length=80))   # allowed (<=253) but > p99
    assert r.status_code == 200
    assert any(w["field"] == "dns_query_length" for w in r.get_json()["warnings"])


# ----------------------------------------------------------------- novelty
def test_every_attack_class_has_severity_profile():
    for c in ATTACK_CLASSES:
        assert c in severity.PROFILES


@pytest.mark.parametrize("vector,score", [
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8),
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H", 7.5),
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N", 6.1),
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N", 5.3),
])
def test_cvss_calculator_matches_first_reference(vector, score):
    assert severity.cvss31_base(vector) == score


@pytest.mark.parametrize("risk,code", [(100, "P1"), (75, "P1"), (74.9, "P2"), (50, "P2"),
                                       (25, "P3"), (24.9, "P4"), (5, "P4"), (4.9, "P5"), (0, "P5")])
def test_priority_boundaries(risk, code):
    assert severity.priority(risk)["code"] == code


def test_risk_formula():
    r = severity.assess(1.0, {"Benign": 0.0, "Remote-Code-Execution": 1.0})
    assert r["risk_score"] == 98.0 and r["priority"]["code"] == "P1"
    assert severity.assess(0.0, {"Remote-Code-Execution": 1.0})["risk_score"] == 0


# ------------------------------------------------------- frontend in sync
def test_frontend_static_schema_matches_backend():
    static = json.loads((ROOT / "frontend/public/data/schema.json").read_text(encoding="utf-8"))
    assert static == json.loads(json.dumps(fs.public_schema()))
