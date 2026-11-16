"""FIXED feature schema for the LSNM2024 detector (single source of truth).

Why 44 features and not 46?
    The CSV has 46 columns. Two of them are TARGETS, not inputs:
      * attack_type  - text name of the attack (multiclass target)
      * label        - 0 = Benign, 1 = Attack     (binary target)
    Feeding a target to the model would leak the answer, so they are removed
    from X.  46 - 2 = 44 input features.  No real feature was dropped.

Every feature below has a FIXED data type and a FIXED allowed range that the
backend enforces on every request (HTTP 400 if violated):
    binary      : exactly 0 or 1
    integer     : whole number within [min, max]
    decimal     : real number within [min, max]
    categorical : one of the listed codes (the dataset authors label-encoded
                  these columns; a code never seen in training is rejected)

`observed`  = min / max seen in the full 150K source file
`typical`   = 1st - 99th percentile in the 100K training data. Values inside
              the allowed range but outside `typical` are accepted, but the
              API returns a warning (the model saw very few such packets).

Allowed ranges were fixed by hand from (a) the protocol limits (e.g. ports
0-65535, TTL 0-255, IPv4 total length <= 65535) and (b) the profile of the
full 150K source file, so every real row of the dataset passes validation.
These numbers are hard-coded on purpose; they do NOT change at runtime.
"""
from __future__ import annotations

import math

REMOVED_COLUMNS = [
    {"name": "attack_type", "dtype": "text",
     "reason": "Multiclass target (name of the attack). Used to train the "
               "attack-type model, never used as an input."},
    {"name": "label", "dtype": "binary",
     "reason": "Binary target (0 = Benign, 1 = Attack). Used to train the "
               "detection model, never used as an input."},
]

GROUPS = {
    "frame": "Frame & IP layer",
    "tcp": "TCP layer",
    "udp_icmp": "UDP / ICMP layer",
    "proto": "Protocol flags",
    "info": "Packet summary",
    "http": "HTTP application layer",
    "dns": "DNS application layer",
    "codes": "Encoded identifiers",
}


def F(name, label, group, dtype, unit, lo, hi, observed, typical, desc,
      allowed=None):
    return {
        "name": name, "label": label, "group": group, "dtype": dtype,
        "unit": unit, "min": lo, "max": hi, "allowed": allowed,
        "observed": observed, "typical": typical, "description": desc,
    }


B = "binary"
I = "integer"
D = "decimal"
C = "categorical"

# Order = exact training column order. DO NOT reorder.
FEATURES = [
    F("frame_length", "Frame length", "frame", I, "bytes", 42, 65535, [42, 65226], [60, 24236],
      "Total captured frame size on the wire. 42 B is the smallest valid Ethernet+ARP frame."),
    F("ip_length", "IP total length", "frame", I, "bytes", 0, 65535, [0, 65212], [40, 24222],
      "IP header + payload length. 0 when the packet has no IP layer (e.g. ARP)."),
    F("ip_ttl", "IP time-to-live", "frame", I, "hops", 0, 255, [0, 255], [39, 127],
      "Hop limit of the packet (8-bit field). 0 when no IP layer."),
    F("ip_flags", "IP flags", "frame", C, "code", 0, 64, [0, 64], [0, 64],
      "IP flag bits as captured (64 = Don't Fragment, 32 = More Fragments).",
      allowed=[0, 2, 32, 64]),
    F("ip_frag_offset", "IP fragment offset", "frame", I, "bytes", 0, 65528, [0, 4440], [0, 0],
      "Offset of this fragment in the original datagram. Non-zero = fragmented packet."),
    F("ip_dscp", "IP DSCP / ToS", "frame", C, "code", 0, 192, [0, 192], [0, 0],
      "Differentiated-services (QoS) byte.", allowed=[0, 4, 8, 16, 192]),
    F("ip_version", "IP version", "frame", C, "code", 0, 6, [0, 6], [4, 4],
      "4 = IPv4, 6 = IPv6, 0 = no IP layer.", allowed=[0, 4, 6]),
    F("tcp_length", "TCP payload length", "tcp", I, "bytes", 0, 65535, [0, 65160], [0, 24170],
      "Bytes of TCP payload carried by this segment."),
    F("tcp_window_size", "TCP window size", "tcp", I, "bytes", 0, 1073725440, [0, 1073725440], [0, 413825],
      "Receive window after window scaling (max 65535 x 2^14 = 1,073,725,440)."),
    F("tcp_flags", "TCP flags (raw)", "tcp", I, "bitmask", 0, 4095, [0, 2242], [0, 24],
      "Raw TCP flag bitmask (12 bits). 2 = SYN, 16 = ACK, 18 = SYN+ACK, 24 = PSH+ACK."),
    F("tcp_syn", "TCP SYN flag", "tcp", B, "flag", 0, 1, [0, 1], [0, 1], "1 if SYN is set (connection opening)."),
    F("tcp_ack", "TCP ACK flag", "tcp", B, "flag", 0, 1, [0, 1], [0, 1], "1 if ACK is set."),
    F("tcp_fin", "TCP FIN flag", "tcp", B, "flag", 0, 1, [0, 1], [0, 1], "1 if FIN is set (connection closing)."),
    F("tcp_rst", "TCP RST flag", "tcp", B, "flag", 0, 1, [0, 1], [0, 1], "1 if RST is set (connection reset)."),
    F("tcp_dst_port", "TCP destination port", "tcp", I, "port", 0, 65535, [0, 65535], [0, 60856],
      "Destination TCP port. 0 when the packet is not TCP."),
    F("tcp_src_port_ephemeral", "Ephemeral source port", "tcp", B, "flag", 0, 1, [0, 1], [0, 1],
      "1 if the TCP source port is in the ephemeral range (client side)."),
    F("udp_length", "UDP length", "udp_icmp", I, "bytes", 0, 65535, [0, 4828], [0, 111],
      "UDP header + payload length. 0 when the packet is not UDP."),
    F("udp_dst_port", "UDP destination port", "udp_icmp", I, "port", 0, 65535, [0, 65024], [0, 38331],
      "Destination UDP port. 0 when the packet is not UDP."),
    F("icmp_type", "ICMP type", "udp_icmp", C, "code", 0, 9, [0, 9], [0, 0],
      "ICMP message type (0 = echo reply / none, 3 = destination unreachable, 9 = router advertisement).",
      allowed=[0, 3, 9]),
    F("dst_port_well_known", "Well-known destination port", "udp_icmp", B, "flag", 0, 1, [0, 1], [0, 1],
      "1 if the destination port is 0-1023 (system service such as 21, 22, 80)."),
    F("payload_ratio", "Payload ratio", "info", D, "ratio", 0.0, 1.0, [0.0, 0.9991], [0.0, 0.9973],
      "Payload bytes / frame bytes. 0 = header only, close to 1 = mostly data."),
    F("frame_layers_count", "Protocol layers in frame", "info", I, "layers", 1, 100, [3, 75], [4, 6],
      "Number of protocol layers Wireshark decoded in the frame."),
    F("is_tcp", "Is TCP", "proto", B, "flag", 0, 1, [0, 1], [0, 1], "1 if the packet's top transport protocol is TCP."),
    F("is_udp", "Is UDP", "proto", B, "flag", 0, 1, [0, 1], [0, 0], "1 if the packet is UDP."),
    F("is_icmp", "Is ICMP", "proto", B, "flag", 0, 1, [0, 1], [0, 1], "1 if the packet is ICMP."),
    F("is_arp", "Is ARP", "proto", B, "flag", 0, 1, [0, 1], [0, 0], "1 if the packet is ARP."),
    F("is_http", "Is HTTP", "proto", B, "flag", 0, 1, [0, 1], [0, 1], "1 if the packet carries HTTP."),
    F("is_dns", "Is DNS", "proto", B, "flag", 0, 1, [0, 1], [0, 1], "1 if the packet carries DNS."),
    F("is_broadcast", "Is broadcast", "proto", B, "flag", 0, 1, [0, 1], [0, 0], "1 if the destination is a broadcast address."),
    F("info_length", "Info text length", "info", I, "characters", 0, 2000, [0, 1114], [12, 129],
      "Length of Wireshark's one-line 'Info' summary of the packet."),
    F("info_word_count", "Info word count", "info", I, "words", 0, 100, [0, 47], [1, 17],
      "Number of words in the 'Info' summary."),
    F("http_method_code", "HTTP method code", "http", C, "code", 0, 7, [0, 7], [0, 1],
      "Label-encoded HTTP request method (0 = no HTTP request).", allowed=[0, 1, 2, 6, 7]),
    F("http_response_code", "HTTP status code", "http", I, "status", 0, 599, [0, 501], [0, 404],
      "HTTP response status (200, 404, 500 ...). 0 = not an HTTP response."),
    F("http_content_length", "HTTP content length", "http", I, "bytes", 0, 20000000, [0, 13582920], [0, 4785],
      "Value of the HTTP Content-Length header."),
    F("http_uri_length", "HTTP URI length", "http", I, "characters", 0, 8192, [0, 2247], [0, 23],
      "Length of the requested URI. Very long URIs are typical of injection payloads."),
    F("http_uri_special_chars", "URI special characters", "http", I, "count", 0, 1000, [0, 196], [0, 0],
      "Count of special characters (' \" < > ; % etc.) in the URI."),
    F("http_has_sql_keyword", "URI has SQL keyword", "http", B, "flag", 0, 1, [0, 1], [0, 0],
      "1 if the URI contains SQL keywords (SELECT, UNION, OR 1=1 ...)."),
    F("http_has_script_tag", "URI has <script> tag", "http", B, "flag", 0, 1, [0, 1], [0, 0],
      "1 if the URI contains a <script> tag (XSS indicator)."),
    F("http_has_cookie", "Has Cookie header", "http", B, "flag", 0, 1, [0, 1], [0, 0], "1 if the HTTP request carries a Cookie header."),
    F("http_has_user_agent", "Has User-Agent header", "http", B, "flag", 0, 1, [0, 1], [0, 0], "1 if the HTTP request carries a User-Agent header."),
    F("dns_query_length", "DNS query length", "dns", I, "characters", 0, 253, [0, 89], [0, 26],
      "Length of the queried domain name. DNS allows at most 253 characters."),
    F("dns_query_type_code", "DNS query type code", "dns", C, "code", 0, 0, [0, 0], [0, 0],
      "Encoded DNS record type. Constant 0 in the whole dataset (zero-variance column, kept "
      "so the model input matches the published dataset).", allowed=[0]),
    F("ethernet_type_code", "EtherType code", "codes", C, "code", 1, 3, [1, 3], [1, 1],
      "Label-encoded EtherType of the frame (1 = IPv4, other codes = IPv6 / ARP).", allowed=[1, 2, 3]),
    F("protocol_code", "Protocol code", "codes", I, "code", 0, 20, [0, 20], [1, 8],
      "Label-encoded highest protocol Wireshark identified (TCP, HTTP, DNS, ICMP ...)."),
]

FEATURE_NAMES = [f["name"] for f in FEATURES]
BY_NAME = {f["name"]: f for f in FEATURES}
assert len(FEATURES) == 44 and len(set(FEATURE_NAMES)) == 44


def range_text(f: dict) -> str:
    if f["allowed"]:
        return "{" + ", ".join(str(v) for v in f["allowed"]) + "}"
    return f"{f['min']} - {f['max']}"


def validate(payload) -> tuple[dict | None, list[dict], list[dict]]:
    """Return (clean_values, errors, warnings). clean_values is None on error."""
    if not isinstance(payload, dict):
        return None, [{"field": None, "error": "Request body must be a JSON object"}], []

    errors: list[dict] = []
    warnings: list[dict] = []
    for name in FEATURE_NAMES:
        if name not in payload:
            errors.append({"field": name, "error": "missing"})
    for key in payload:
        if key not in BY_NAME:
            errors.append({"field": key, "error": "unknown feature"})

    clean: dict[str, float] = {}
    for name in FEATURE_NAMES:
        if name not in payload:
            continue
        f = BY_NAME[name]
        v = payload[name]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            errors.append({"field": name, "error": "must be a finite number"})
            continue
        if f["dtype"] in (B, I, C) and float(v) != int(v):
            errors.append({"field": name, "error": f"must be a whole number ({f['dtype']})"})
            continue
        if f["dtype"] == B and v not in (0, 1):
            errors.append({"field": name, "error": "must be 0 or 1 (binary)"})
            continue
        if f["allowed"] is not None and int(v) not in f["allowed"]:
            errors.append({"field": name, "error": f"must be one of {range_text(f)}"})
            continue
        if not (f["min"] <= v <= f["max"]):
            errors.append({"field": name, "error": f"out of range {range_text(f)} {f['unit']}"})
            continue
        lo, hi = f["typical"]
        if f["dtype"] != B and not (lo <= v <= hi):
            warnings.append({"field": name, "value": v,
                             "message": f"outside typical training range {lo} - {hi}"})
        clean[name] = float(v)

    if errors:
        return None, errors, warnings
    return clean, [], warnings


def public_schema() -> dict:
    return {
        "feature_count": len(FEATURES),
        "csv_columns": len(FEATURES) + len(REMOVED_COLUMNS),
        "removed_columns": REMOVED_COLUMNS,
        "groups": GROUPS,
        "features": [dict(f, range_text=range_text(f)) for f in FEATURES],
    }
