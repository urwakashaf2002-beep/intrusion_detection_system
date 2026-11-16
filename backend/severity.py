"""NOVELTY: Severity-aware risk triage for IDS detections.

The base paper (Abu Al-Haija et al., 2025) stops at "this packet is attack X".
It gives every detection the same weight, so a port scan and a remote-code-
execution look equally urgent to the analyst. This module adds:

1. A CVSS v3.1 base vector for every LSNM2024 attack type. The base score is
   COMPUTED with the official FIRST CVSS v3.1 equations (not typed by hand),
   so anyone can check it in the FIRST online calculator.
2. A MITRE ATT&CK technique for every attack type (common vocabulary for SOCs).
3. A risk score  R = 100 * P(attack) * E[CVSS | attack] / 10   (0 - 100)
   - P(attack)      : probability from the binary detector (likelihood)
   - E[CVSS|attack] : expected severity over the multiclass attack-type
                      probabilities (impact)
   This follows the classic  risk = likelihood x impact  model of
   NIST SP 800-30 Rev.1. It turns two separate model outputs into ONE
   number that can be used to sort an alert queue.
4. A priority level (P1 Critical ... P4 Low / Informational) and a short,
   NIST SP 800-61 style response playbook for the analyst.

The CVSS vectors are the author's own assessment of a *typical* instance of
each attack in the LSNM2024 lab (Kali -> pfSense -> OWASP/Metasploitable
targets). They are documented with a reason so they can be challenged.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------- CVSS v3.1
# Metric weights from the FIRST CVSS v3.1 specification, section 7.4
AV = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}
AC = {"L": 0.77, "H": 0.44}
PR_U = {"N": 0.85, "L": 0.62, "H": 0.27}
PR_C = {"N": 0.85, "L": 0.68, "H": 0.5}
UI = {"N": 0.85, "R": 0.62}
CIA = {"H": 0.56, "L": 0.22, "N": 0.0}


def roundup(x: float) -> float:
    """CVSS v3.1 Roundup (Appendix A): smallest 1-decimal value >= x."""
    i = int(round(x * 100000))
    if i % 10000 == 0:
        return i / 100000.0
    return (math.floor(i / 10000) + 1) / 10.0


def cvss31_base(vector: str) -> float:
    m = dict(p.split(":") for p in vector.split("/") if ":" in p and not p.startswith("CVSS"))
    changed = m["S"] == "C"
    iss = 1 - (1 - CIA[m["C"]]) * (1 - CIA[m["I"]]) * (1 - CIA[m["A"]])
    if changed:
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
    else:
        impact = 6.42 * iss
    pr = (PR_C if changed else PR_U)[m["PR"]]
    exploit = 8.22 * AV[m["AV"]] * AC[m["AC"]] * pr * UI[m["UI"]]
    if impact <= 0:
        return 0.0
    if changed:
        return roundup(min(1.08 * (impact + exploit), 10))
    return roundup(min(impact + exploit, 10))


def cvss_rating(score: float) -> str:
    if score == 0:
        return "None"
    if score < 4.0:
        return "Low"
    if score < 7.0:
        return "Medium"
    if score < 9.0:
        return "High"
    return "Critical"


# ------------------------------------------------------- per-attack profile
P = "CVSS:3.1/"
PROFILES = {
    "Benign": dict(
        vector=None, attack="-", technique="-", tactic="-",
        reason="Normal traffic.",
        actions=["No action required.", "Keep normal monitoring."]),
    "Remote-Code-Execution": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        technique="T1190", attack="Exploit Public-Facing Application", tactic="Initial Access",
        reason="Unauthenticated attacker runs arbitrary code over the network: full loss of C, I and A.",
        actions=["Isolate the target host from the network immediately.",
                 "Block the source IP at the pfSense/perimeter firewall.",
                 "Capture memory/disk image for forensics before reboot.",
                 "Patch or disable the vulnerable service; rotate all credentials on the host."]),
    "SQL-Injection": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N",
        technique="T1190", attack="Exploit Public-Facing Application", tactic="Initial Access",
        reason="Database can be read and modified remotely without login (C:H, I:H); service stays up.",
        actions=["Block the source IP and enable WAF SQLi rules.",
                 "Review DB logs for data exfiltration or modified rows.",
                 "Fix the query with parameterised statements; rotate DB credentials."]),
    "Exploiting-FTP": dict(
        vector=P + "AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H",
        technique="T1190", attack="Exploit Public-Facing Application", tactic="Initial Access",
        reason="Exploit of a vulnerable FTP daemon can give a shell; needs a specific vulnerable version (AC:H).",
        actions=["Disable or isolate the FTP service.",
                 "Check for backdoor shells / new users on the server.",
                 "Upgrade the FTP daemon or migrate to SFTP."]),
    "MITM-ARP-Spoofing": dict(
        vector=P + "AV:A/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N",
        technique="T1557.002", attack="Adversary-in-the-Middle: ARP Cache Poisoning", tactic="Credential Access",
        reason="Attacker on the same LAN (AV:A) can read and alter traffic of other hosts.",
        actions=["Locate the spoofing MAC on the switch and shut the port.",
                 "Enable Dynamic ARP Inspection / static ARP for gateways.",
                 "Force re-authentication of users on the affected segment."]),
    "DDOS-UDP": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:N/A:H",
        technique="T1498.001", attack="Network Denial of Service: Direct Network Flood", tactic="Impact",
        reason="Distributed flood exhausts bandwidth of the whole link, affecting other systems (S:C).",
        actions=["Enable upstream rate-limiting / ISP scrubbing.",
                 "Drop the flooding protocol/port at the edge.",
                 "Monitor service availability and scale out if possible."]),
    "DDOS-ICMP": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:N/A:H",
        technique="T1498.001", attack="Network Denial of Service: Direct Network Flood", tactic="Impact",
        reason="Distributed ICMP flood saturates the link for every host behind it (S:C).",
        actions=["Rate-limit ICMP echo at the perimeter.",
                 "Request upstream filtering for the source ranges."]),
    "DDOS-RAWIP": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:N/A:H",
        technique="T1498.001", attack="Network Denial of Service: Direct Network Flood", tactic="Impact",
        reason="Distributed raw-IP flood saturates the link for every host behind it (S:C).",
        actions=["Apply ACLs dropping malformed / raw IP protocols at the edge.",
                 "Request upstream filtering."]),
    "DOS": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H",
        technique="T1499", attack="Endpoint Denial of Service", tactic="Impact",
        reason="Single-source attack makes the target service unavailable (A:H only).",
        actions=["Block the source IP.", "Enable connection limits on the target service."]),
    "SYN-Flood": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H",
        technique="T1499.001", attack="Endpoint DoS: OS Exhaustion Flood", tactic="Impact",
        reason="Half-open TCP connections exhaust the server backlog (A:H).",
        actions=["Enable SYN cookies on the server.", "Rate-limit SYN packets per source at the firewall."]),
    "ICMP-Flood": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H",
        technique="T1498.001", attack="Network Denial of Service: Direct Network Flood", tactic="Impact",
        reason="ICMP echo flood consumes target bandwidth and CPU (A:H).",
        actions=["Rate-limit or drop ICMP echo requests at the edge."]),
    "SSH-BruteForce": dict(
        vector=P + "AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N",
        technique="T1110.001", attack="Brute Force: Password Guessing", tactic="Credential Access",
        reason="Successful guess gives an interactive shell (C:H, I:H); success depends on weak passwords (AC:H).",
        actions=["Block the source IP (fail2ban).", "Check auth logs for any successful login.",
                 "Enforce key-based SSH login and disable password auth."]),
    "FTP-BruteForce": dict(
        vector=P + "AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:L/A:N",
        technique="T1110.001", attack="Brute Force: Password Guessing", tactic="Credential Access",
        reason="Successful guess exposes files (C:H) with limited write ability (I:L).",
        actions=["Block the source IP.", "Lock the targeted account and reset its password.",
                 "Replace FTP with SFTP."]),
    "XSS": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N",
        technique="T1189", attack="Drive-by Compromise", tactic="Initial Access",
        reason="Needs a victim to open the page (UI:R); runs in the victim's browser (S:C) with limited impact.",
        actions=["Sanitise / encode output in the web application.",
                 "Add a Content-Security-Policy header.",
                 "Invalidate sessions that may have been stolen."]),
    "Port-Scanning": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N",
        technique="T1046", attack="Network Service Discovery", tactic="Discovery",
        reason="Reconnaissance: reveals open services (C:L) but causes no direct damage.",
        actions=["Log and watch the source for follow-up attacks.",
                 "Close unused ports; consider temporary block of the scanner."]),
    "Fuzzing": dict(
        vector=P + "AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L",
        technique="T1595.002", attack="Active Scanning: Vulnerability Scanning", tactic="Reconnaissance",
        reason="Malformed input probing for bugs; may degrade the service (A:L).",
        actions=["Rate-limit the source.", "Review application error logs for crashes.",
                 "Report crashing inputs to developers."]),
}

for _name, _p in PROFILES.items():
    _p["cvss"] = cvss31_base(_p["vector"]) if _p["vector"] else 0.0
    _p["rating"] = cvss_rating(_p["cvss"])

# ---------------------------------------------------------------- priority
PRIORITY_BANDS = [  # (min risk score, level, label, SLA)
    (75, "P1", "Critical", "Respond immediately (minutes)"),
    (50, "P2", "High", "Respond within 1 hour"),
    (25, "P3", "Medium", "Investigate within 24 hours"),
    (5, "P4", "Low", "Review in daily report"),
    (0, "P5", "Informational", "No action - log only"),
]


def priority(risk: float) -> dict:
    for lo, code, label, sla in PRIORITY_BANDS:
        if risk >= lo:
            return {"code": code, "label": label, "sla": sla}
    return {"code": "P5", "label": "Informational", "sla": "No action - log only"}


def assess(p_attack: float, type_probs: dict[str, float]) -> dict:
    """Combine detector probability and attack-type probabilities into a risk."""
    attack_probs = {k: v for k, v in type_probs.items() if k != "Benign"}
    total = sum(attack_probs.values())
    if total <= 0:
        expected = 0.0
    else:
        expected = sum(PROFILES[k]["cvss"] * v for k, v in attack_probs.items()) / total
    top_type = max(attack_probs, key=attack_probs.get) if attack_probs else "Benign"
    risk = round(100 * p_attack * expected / 10, 1)
    return {
        "risk_score": risk,
        "expected_cvss": round(expected, 2),
        "priority": priority(risk),
        "likely_attack": top_type,
    }


def severity_table() -> list[dict]:
    rows = []
    for name, p in PROFILES.items():
        rows.append({
            "attack_type": name, "cvss_vector": p["vector"], "cvss": p["cvss"],
            "rating": p["rating"], "technique": p["technique"], "technique_name": p["attack"],
            "tactic": p["tactic"], "reason": p["reason"], "actions": p["actions"],
        })
    return sorted(rows, key=lambda r: -r["cvss"])
