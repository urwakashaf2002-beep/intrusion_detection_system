# What to test and which inputs to use

Start both servers first (backend: `python backend\app.py`, frontend: `cd frontend; npm start`),
then open http://localhost:4200 and check the nav pill says **API ONLINE**.

## A. Website tests (Analyzer page)

### 1. Valid packets (one click each)
Click a sample chip; the analysis runs on its own.

| Click chip | Expected verdict | Expected priority | Risk (approx) |
|---|---|---|---|
| Benign | ✔ BENIGN | P5 Informational | ~0 |
| Remote-Code-Execution | ⚠ ATTACK, CVSS 9.8 Critical | P1 Critical | ~98 |
| SQL-Injection | ⚠ ATTACK, CVSS 9.1 Critical | P1 Critical | ~91 |
| Port-Scanning | ⚠ ATTACK, CVSS 5.3 Medium | P2 or P3 | ~53 |

**Novelty check:** after clicking Port-Scanning, RCE and Benign, the **Triage queue** lists them highest risk first
(RCE → Port-Scan → Benign).

### 2. Range validation (the thing sir asked for)
Load **Benign**, open a group, change ONE field to the value below and press **Analyze packet**.

| Field (group) | Type in | Expected message |
|---|---|---|
| DNS query length (DNS) | `300` | ✖ range 0 – 253 |
| DNS query length (DNS) | `12.5` | ✖ whole number only |
| DNS query length (DNS) | `80` | ⚠ unusual (typical 0 – 26) — still allowed |
| IP time-to-live (Frame & IP) | `300` | ✖ range 0 – 255 |
| TCP destination port (TCP) | `70000` | ✖ range 0 – 65535 |
| Payload ratio (Packet summary) | `1.5` | ✖ range 0 – 1 |
| Frame length (Frame & IP) | `20` | ✖ range 42 – 65535 |
| Any field | leave empty, press Analyze | "N field(s) missing or out of range" |

Binary fields only offer **0 / 1** buttons, and categorical fields (e.g. IP version: 0, 4, 6) are dropdowns, so a wrong
value can't be typed into them. The backend still rejects one sent directly (see B).

### 3. Pages
Open each page from the nav: Analyzer, Novelty (severity table, 16 rows), Models (switch the two tabs),
Features (search `dns`, filter `binary` → 17), Research (15 references open in new tabs).

## B. Backend API tests (PowerShell, Flask running)

Health:
```powershell
Invoke-RestMethod http://127.0.0.1:5000/health
```

Valid packet (uses the saved Benign sample):
```powershell
$body = Get-Content backend\test_payload.json -Raw
Invoke-RestMethod http://127.0.0.1:5000/predict -Method Post -ContentType 'application/json' -Body $body
```
Expect `prediction_label: Benign`, `risk.priority.code: P5`.

Invalid packet → HTTP 400 with every error listed:
```powershell
$p = Get-Content backend\test_payload.json -Raw | ConvertFrom-Json
$p.dns_query_length = 300; $p.tcp_syn = 2; $p.ip_version = 5
try { Invoke-RestMethod http://127.0.0.1:5000/predict -Method Post -ContentType 'application/json' -Body ($p | ConvertTo-Json) }
catch { $_.ErrorDetails.Message }
```
Expect: `out of range 0 - 253`, `must be 0 or 1 (binary)`, `must be one of {0, 4, 6}`.

Other endpoints: `/schema` (44 features with ranges), `/metrics`, `/severity`, `/samples`.

## C. Automated tests
```powershell
python -m pytest -q backend\tests       # 34 tests: API, 9 invalid inputs, CVSS values, priority bands, schema sync
cd frontend; npx ng test --watch=false  # 3 tests: app shell, page routes, range check
```

## D. Manual input for a full attack packet (optional)
Fill every field with the RCE sample values (or just click the chip):
frame_length 526, ip_length 512, ip_ttl 64, ip_flags 64, ip_version 4, tcp_length 460, tcp_window_size 6912,
tcp_flags 24, tcp_ack 1, tcp_dst_port 37747, payload_ratio 0.8745, frame_layers_count 6, is_http 1,
info_length 35, info_word_count 5, http_response_code 404, http_content_length 294,
ethernet_type_code 1, protocol_code 5. **Every other field = 0.**
Expected: ⚠ ATTACK · Remote-Code-Execution · P1.
