import os
import smtplib
import unittest
from unittest import mock

import reporting
import smtp_sender


class ReportTests(unittest.TestCase):
    def test_pdf_is_produced(self):
        pdf = reporting.build_report_pdf(1, {"Jitter(%)": 0.0071}, ["Jitter(%)"], stage="Stage 1")
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertGreater(len(pdf), 1000)

    def test_pdf_handles_missing_feature_value(self):
        pdf = reporting.build_report_pdf(0, {}, ["HNR"])
        self.assertTrue(pdf.startswith(b"%PDF-"))


class SmtpSenderTests(unittest.TestCase):
    def test_message_has_pdf_attachment_and_headers(self):
        msg = smtp_sender.build_message("me@gmail.com", "doc@example.com", "Report", "body",
                                        attachment=b"%PDF-1.4 test", attachment_name="r.pdf")
        self.assertEqual(msg["To"], "doc@example.com")
        self.assertEqual(msg["Subject"], "Report")
        parts = [p.get_content_type() for p in msg.iter_attachments()]
        self.assertEqual(parts, ["application/pdf"])
        self.assertEqual(next(msg.iter_attachments()).get_filename(), "r.pdf")

    def test_missing_credentials_raise_clear_error(self):
        with mock.patch.dict(os.environ, {"GMAIL_USER": "", "GMAIL_APP_PASSWORD": ""}, clear=False):
            with self.assertRaises(smtp_sender.MailError) as ctx:
                smtp_sender.send_email("a@b.com", "s", "t")
        self.assertIn("GMAIL_USER", str(ctx.exception))

    def test_app_password_spaces_are_removed(self):
        with mock.patch.dict(os.environ, {"GMAIL_USER": "me@gmail.com",
                                          "GMAIL_APP_PASSWORD": "abcd efgh ijkl mnop"}):
            cfg = smtp_sender.config_from_env()
        self.assertEqual(cfg["password"], "abcdefghijklmnop")

    def test_falls_back_from_465_to_587(self):
        calls = []

        def fake_attempt(port, msg, user, password, timeout=15):
            calls.append(port)
            if port == 465:
                raise OSError("timed out")

        cfg = {"user": "me@gmail.com", "password": "x"}
        with mock.patch.object(smtp_sender, "_attempt", side_effect=fake_attempt):
            smtp_sender.send_email("a@b.com", "s", "t", cfg=cfg)
        self.assertEqual(calls, [465, 587])

    def test_auth_failure_does_not_retry(self):
        calls = []

        def fake_attempt(port, msg, user, password, timeout=15):
            calls.append(port)
            raise smtplib.SMTPAuthenticationError(535, b"bad credentials")

        cfg = {"user": "me@gmail.com", "password": "x"}
        with mock.patch.object(smtp_sender, "_attempt", side_effect=fake_attempt):
            with self.assertRaises(smtp_sender.MailError) as ctx:
                smtp_sender.send_email("a@b.com", "s", "t", cfg=cfg)
        self.assertEqual(calls, [465])
        self.assertIn("rejected the login", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
