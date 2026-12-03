# -*- coding: utf-8 -*-
"""
Validate outbound e-mail (MAIL_*) settings.

Kept free of Superdesk/Flask imports so it can be unit-tested anywhere and
used both at server boot (app.py) and by the post-deploy check
(scripts/mail_healthcheck.py).

Background: when .env lacked MAIL_* values, settings fell back to the
Sourcefabric Gmail defaults and every reset/invite e-mail failed with
"SMTP AUTH extension not supported by server". These checks make that state
loud instead of silent.
"""

# Hosts / senders that must never be used by this deployment.
LEGACY_MAIL_HOSTS = ("googlemail.com", "gmail.com")
LEGACY_MAIL_SENDERS = ("liveblogsf@gmail.com",)


def is_truthy(value):
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def find_mail_config_problems(config):
    """
    Return ``(errors, warnings)`` for a Flask-style config mapping.

    ``errors`` mean outbound mail will not work (or would use a forbidden
    account). ``warnings`` mean the instance is not configured for production.
    """
    errors = []
    warnings = []

    server = str(config.get("MAIL_SERVER") or "").strip().lower()
    sender = str(config.get("MAIL_FROM") or "").strip().lower()
    suppress = is_truthy(config.get("MAIL_SUPPRESS_SEND"))

    if not server:
        errors.append("MAIL_SERVER is empty (expected smtp.mandrillapp.com).")
    elif any(
        server == host or server.endswith("." + host) for host in LEGACY_MAIL_HOSTS
    ):
        errors.append(
            "MAIL_SERVER is the legacy Gmail default (%s). Set MAIL_SERVER=smtp.mandrillapp.com in .env."
            % server
        )

    if not sender:
        errors.append("MAIL_FROM is empty (expected geen-antwoord@maroelamedia.co.za).")
    elif sender in LEGACY_MAIL_SENDERS:
        errors.append(
            "MAIL_FROM is the legacy sender (%s). Set MAIL_FROM in .env." % sender
        )

    if not config.get("MAIL_USERNAME") and not suppress:
        errors.append("MAIL_USERNAME is empty.")

    if not config.get("MAIL_PASSWORD") and not suppress:
        errors.append("MAIL_PASSWORD is empty, so SMTP login cannot succeed.")

    if is_truthy(config.get("MAIL_USE_TLS")) and is_truthy(config.get("MAIL_USE_SSL")):
        errors.append("MAIL_USE_TLS and MAIL_USE_SSL cannot both be true.")

    if is_truthy(config.get("SUPERDESK_TESTING")):
        warnings.append(
            "SUPERDESK_TESTING=true: production must use false "
            "(forces a single worker and skips blog-invite e-mails)."
        )

    if suppress:
        warnings.append("MAIL_SUPPRESS_SEND=true: no e-mail will leave this server.")

    return errors, warnings
