#!/usr/bin/env python3
"""Check that this Python can negotiate post-quantum TLS key exchange.

OpenSSL 3.5+ offers the hybrid X25519MLKEM768 group first by default, so
any TLS 1.3 client built on it (stdlib ssl, httpx, the OpenAI and MultiMail
SDKs) gets post-quantum key exchange with no code changes. OpenSSL 3.0.x and
LibreSSL do not offer it and silently fall back to classical X25519.

This script uses only the standard library and never changes TLS settings
beyond requiring TLS 1.3 for its own probe.

    python3 scripts/check_pqc_tls.py           # version check only
    python3 scripts/check_pqc_tls.py --probe   # also handshake with the APIs

Exit status: 0 when OpenSSL >= 3.5.0 (and every probe negotiated TLS 1.3),
1 otherwise.
"""

from __future__ import annotations

import argparse
import socket
import ssl
import sys

MIN_OPENSSL = (3, 5, 0)
PQC_GROUP = "X25519MLKEM768"
DEFAULT_HOSTS = ("api.multimail.dev", "api.openai.com")


def openssl_ok(version_info: tuple = ssl.OPENSSL_VERSION_INFO,
               version_str: str = ssl.OPENSSL_VERSION) -> bool:
    """True when the linked library is OpenSSL (not LibreSSL) >= 3.5.0."""
    if not version_str.startswith("OpenSSL"):
        return False
    return tuple(version_info[:3]) >= MIN_OPENSSL


def make_context() -> ssl.SSLContext:
    """Default verified context, pinned to TLS 1.3 (ML-KEM groups need 1.3)."""
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    return ctx


def probe(host: str, port: int = 443, timeout: float = 10.0) -> dict:
    """Handshake only: connect, negotiate, close. Sends no application data."""
    ctx = make_context()
    with socket.create_connection((host, port), timeout=timeout) as raw:
        with ctx.wrap_socket(raw, server_hostname=host) as tls:
            group_fn = getattr(tls, "group", None)  # Python 3.15+
            return {
                "host": host,
                "version": tls.version(),
                "cipher": tls.cipher()[0],
                "group": group_fn() if callable(group_fn) else None,
            }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--probe", action="store_true",
                        help="handshake with the API hosts and print the result")
    parser.add_argument("--host", action="append", dest="hosts",
                        help="host to probe (repeatable; default: MultiMail and OpenAI APIs)")
    args = parser.parse_args(argv)

    print(f"Python  {sys.version.split()[0]}")
    print(f"Linked  {ssl.OPENSSL_VERSION}")
    if not openssl_ok():
        print(f"FAIL    need OpenSSL >= {'.'.join(map(str, MIN_OPENSSL))} for {PQC_GROUP}; "
              "this interpreter will fall back to classical key exchange.")
        print("        Fix: `uv python install 3.12` (uv's builds bundle OpenSSL 3.5+) "
              "or use a Python linked against OpenSSL 3.5+.")
        return 1
    print(f"OK      OpenSSL offers {PQC_GROUP} by default for TLS 1.3")

    if not args.probe:
        return 0

    status = 0
    for host in args.hosts or DEFAULT_HOSTS:
        try:
            r = probe(host)
        except (OSError, ssl.SSLError) as exc:
            print(f"FAIL    {host}: {exc}")
            status = 1
            continue
        if r["group"] not in (None, PQC_GROUP):
            print(f"FAIL    {host}: {r['version']} negotiated classical group {r['group']}")
            status = 1
            continue
        print(f"OK      {host}: {r['version']} {r['cipher']} group={r['group'] or 'n/a'}")
        if r["group"] is None:
            print(f"        Python < 3.15 cannot report the group; confirm with "
                  f"`openssl s_client -connect {host}:443 -tls1_3 </dev/null | grep group`")
    return status


if __name__ == "__main__":
    sys.exit(main())
