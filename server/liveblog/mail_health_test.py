# -*- coding: utf-8 -*-
import unittest

from liveblog.mail_health import find_mail_config_problems, is_truthy

MANDRILL_GOOD = {
    "MAIL_SERVER": "smtp.mandrillapp.com",
    "MAIL_PORT": 587,
    "MAIL_USE_TLS": True,
    "MAIL_USE_SSL": False,
    "MAIL_USERNAME": "Maroela Media",
    "MAIL_PASSWORD": "md-test-key",
    "MAIL_FROM": "geen-antwoord@maroelamedia.co.za",
    "MAIL_SUPPRESS_SEND": False,
    "SUPERDESK_TESTING": False,
}


class MailHealthTest(unittest.TestCase):
    def test_correct_mandrill_config_has_no_errors_or_warnings(self):
        errors, warnings = find_mail_config_problems(MANDRILL_GOOD)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_legacy_gmail_fallback_is_an_error(self):
        config = dict(
            MANDRILL_GOOD,
            MAIL_SERVER="smtp.googlemail.com",
            MAIL_USE_TLS=False,
            MAIL_FROM="liveblogsf@gmail.com",
            MAIL_USERNAME="liveblogsf@gmail.com",
            MAIL_PASSWORD="",
        )
        errors, _ = find_mail_config_problems(config)
        joined = " ".join(errors)
        self.assertIn("legacy Gmail default", joined)
        self.assertIn("legacy sender", joined)
        self.assertIn("MAIL_PASSWORD is empty", joined)

    def test_missing_server_and_password_are_errors(self):
        config = dict(MANDRILL_GOOD, MAIL_SERVER="", MAIL_PASSWORD="")
        errors, _ = find_mail_config_problems(config)
        self.assertTrue(any("MAIL_SERVER is empty" in e for e in errors))
        self.assertTrue(any("MAIL_PASSWORD is empty" in e for e in errors))

    def test_empty_password_is_allowed_when_send_is_suppressed(self):
        config = dict(MANDRILL_GOOD, MAIL_PASSWORD="", MAIL_SUPPRESS_SEND=True)
        errors, warnings = find_mail_config_problems(config)
        self.assertEqual(errors, [])
        self.assertTrue(any("MAIL_SUPPRESS_SEND" in w for w in warnings))

    def test_ci_suppressed_config_without_credentials_passes(self):
        config = dict(
            MANDRILL_GOOD,
            MAIL_SERVER="localhost",
            MAIL_USERNAME="",
            MAIL_PASSWORD="",
            MAIL_SUPPRESS_SEND=True,
        )
        errors, _ = find_mail_config_problems(config)
        self.assertEqual(errors, [])

    def test_testing_flag_is_a_warning_not_an_error(self):
        config = dict(MANDRILL_GOOD, SUPERDESK_TESTING="true")
        errors, warnings = find_mail_config_problems(config)
        self.assertEqual(errors, [])
        self.assertTrue(any("SUPERDESK_TESTING" in w for w in warnings))

    def test_tls_and_ssl_together_is_an_error(self):
        config = dict(MANDRILL_GOOD, MAIL_USE_SSL=True)
        errors, _ = find_mail_config_problems(config)
        self.assertTrue(any("cannot both be true" in e for e in errors))

    def test_host_match_is_exact_or_subdomain_not_substring(self):
        config = dict(MANDRILL_GOOD, MAIL_SERVER="smtp.mygmail.company.example")
        errors, _ = find_mail_config_problems(config)
        self.assertFalse(any("legacy Gmail" in e for e in errors))

    def test_is_truthy_handles_env_strings(self):
        self.assertTrue(is_truthy("TRUE"))
        self.assertTrue(is_truthy("1"))
        self.assertFalse(is_truthy("False"))
        self.assertFalse(is_truthy(""))
        self.assertFalse(is_truthy(None))
