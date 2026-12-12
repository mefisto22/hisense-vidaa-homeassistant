#!/usr/bin/env python3
"""
extract_vidaa_cert.py — Extract the VIDAA client certificate from the official
VIDAA Android app and write a single uploadable PEM for Home Assistant.

Modern Hisense/VIDAA TVs (UPnP transport_protocol >= 3290) require mutual TLS
on their MQTT control broker (TCP 36669). The required client certificate is
embedded in the official "VIDAA Smart TV" Android app
(package: com.universal.remote.multi) as a PKCS#12 keystore
(res/raw/client_mobile_android.p12).

This script does NOT download anything and ships no certificate. You supply
the APK you obtained yourself (e.g. the official app from your own device /
Google Play). It extracts the keystore, converts it to a PEM containing the
certificate + unencrypted private key, and writes `vidaa_client.pem`, which you
upload in the VIDAA Smart TV integration's config flow.

IMPORTANT: Use the **VIDAA Smart TV** app (com.universal.remote.multi).
Do NOT use the older **RemoteNOW** app (com.universal.remote.ms) — its
certificate (CN=remoteclientmobile) is rejected by modern TVs with MQTT
reason code 135 (Not authorized).

Usage:
    pip install cryptography
    python3 extract_vidaa_cert.py /path/to/vidaa_app.apk
    # -> writes vidaa_client.pem in the current directory

Requires: Python 3.9+, cryptography
"""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

try:
    from cryptography.hazmat.primitives.serialization import (
        pkcs12, Encoding, PrivateFormat, NoEncryption,
    )
except ImportError:
    sys.exit("Missing dependency. Run:  pip install cryptography")

# Keystore paths seen across VIDAA / RemoteNOW / OEM-rebranded apps.
P12_CANDIDATES = (
    "res/raw/client_mobile_android.p12",   # VIDAA Smart TV app (modern, correct)
    "assets/client_mobile_android.p12",
    "res/El.p12", "res/el.p12", "res/3R.p12",
    "assets/El.p12",
    "res/raw/remoteclientmobile.p12",       # RemoteNOW app (legacy — wrong for 3290+)
)

# Publicly documented keystore passwords baked into these apps.
KNOWN_PASSWORDS = (
    b"186e990688070325a1c4b0ce275d2388",   # VIDAA 2024 app (client_mobile_android.p12)
    b"multiscreen123",                      # RemoteNOW app (remoteclientmobile.p12)
    b"multiremote",
    b"",
)


def _read_p12_from_zip(zf: zipfile.ZipFile) -> tuple[str, bytes] | None:
    names = {n.lower(): n for n in zf.namelist()}
    for cand in P12_CANDIDATES:
        if cand.lower() in names:
            return names[cand.lower()], zf.read(names[cand.lower()])
    for n in zf.namelist():
        if n.lower().endswith((".p12", ".pfx")) and not n.startswith("__MACOSX"):
            return n, zf.read(n)
    return None


def find_p12(apk_path: Path) -> tuple[str, bytes]:
    if not zipfile.is_zipfile(apk_path):
        raise SystemExit(f"Not a zip/APK/XAPK file: {apk_path}")
    with zipfile.ZipFile(apk_path) as zf:
        found = _read_p12_from_zip(zf)
        if found:
            return found
        # XAPK: look inside the base .apk entries
        for n in zf.namelist():
            if n.lower().endswith(".apk"):
                with zipfile.ZipFile(io.BytesIO(zf.read(n))) as inner:
                    found = _read_p12_from_zip(inner)
                    if found:
                        return f"{n}!{found[0]}", found[1]
    raise SystemExit(
        "No PKCS#12 keystore found in the APK. Are you sure this is the "
        "VIDAA Smart TV app (com.universal.remote.multi)?"
    )


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    apk = Path(sys.argv[1]).expanduser()
    out = Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else Path("vidaa_client.pem")
    if not apk.is_file():
        sys.exit(f"File not found: {apk}")

    entry, p12_bytes = find_p12(apk)
    print(f"Found keystore: {entry} ({len(p12_bytes)} bytes)")

    key = cert = None
    for pw in KNOWN_PASSWORDS:
        try:
            key, cert, _ = pkcs12.load_key_and_certificates(p12_bytes, pw if pw else None)
        except Exception:
            continue
        if key and cert:
            print(f"Opened with password: {pw.decode() or '(empty)'}")
            break
    if not (key and cert):
        sys.exit("Could not open the keystore with any known password.")

    cn = cert.subject.rfc4514_string()
    print(f"Certificate subject: {cn}")
    if "remoteclientmobile" in cn:
        print(
            "\nWARNING: this is the RemoteNOW (legacy) certificate. Modern TVs "
            "(transport_protocol >= 3290) reject it with MQTT code 135.\n"
            "Use the VIDAA Smart TV app (com.universal.remote.multi) instead "
            "— its cert is CN=VidaaAppAndroidV01.\n"
        )

    combined = cert.public_bytes(Encoding.PEM) + key.private_bytes(
        Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()
    )
    out.write_bytes(combined)
    print(f"\nWrote {out}  ({len(combined)} bytes)")
    print("Upload this file in Home Assistant: VIDAA Smart TV integration -> "
          "certificate step.")


if __name__ == "__main__":
    main()
