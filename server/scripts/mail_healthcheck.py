#!/usr/bin/env python3
"""
Post-deploy mail health check. Runs INSIDE the liveblog-server container:

    docker compose exec -T server python3 /opt/server/scripts/mail_healthcheck.py

1. Validates the MAIL_* config the app actually loaded (liveblog/mail_health.py).
2. Opens the SMTP connection to MAIL_SERVER, runs STARTTLS if enabled, and LOGIN.

It never sends an e-mail. Exit code 0 = config OK and SMTP login accepted.
"""

import os
import smtplib
import ssl
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liveblog.mail_health import find_mail_config_problems, is_truthy  # noqa: E402


def main():
    from app import get_app

    config = get_app().config
    errors, warnings = find_mail_config_problems(config)
    for message in warnings:
        print("WARN:", message)
    for message in errors:
        print("ERROR:", message)
    if errors:
        return 1

    host = config["MAIL_SERVER"]
    port = int(config["MAIL_PORT"])
    username = config["MAIL_USERNAME"]
    password = config["MAIL_PASSWORD"]
    use_tls = is_truthy(config["MAIL_USE_TLS"])
    use_ssl = is_truthy(config["MAIL_USE_SSL"])

    print(
        "SMTP %s:%s tls=%s ssl=%s user=%r from=%s"
        % (host, port, use_tls, use_ssl, username, config["MAIL_FROM"])
    )

    try:
        context = ssl.create_default_context()
        if use_ssl:
            server = smtplib.SMTP_SSL(host, port, timeout=20, context=context)
        else:
            server = smtplib.SMTP(host, port, timeout=20)
        with server:
            server.ehlo()
            if use_tls:
                server.starttls(context=context)
                server.ehlo()
            if password:
                server.login(username, password)
    except Exception as exc:  # noqa: BLE001 - report any SMTP failure verbatim
        print("FAIL: SMTP %s: %s" % (type(exc).__name__, exc))
        return 1

    print("OK: SMTP login accepted by %s (no e-mail sent)" % host)
    return 0


if __name__ == "__main__":
    sys.exit(main())
