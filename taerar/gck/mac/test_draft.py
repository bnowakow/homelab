import unittest
from unittest.mock import Mock, patch
from draft import FORM, date_value, gck, login, attach


class PortalTest(unittest.TestCase):
    def test_login_uses_shared_verification(self):
        page = Mock()
        with patch.object(gck, "read_credentials", return_value=("example","test")), \
             patch.object(gck, "navigate") as navigate, patch.object(gck, "submit_login") as submit, \
             patch.object(gck, "open_report_list") as verify:
            login(page)
            navigate.assert_called_once_with(page, gck.LOGIN)
            submit.assert_called_once_with(page, ("example", "test"))
            verify.assert_called_once_with(page)

    def test_reject_foreign_origin(self):
        page = Mock(url="https://example.org" + FORM)
        with self.assertRaises(RuntimeError):
            attach(page, ["photo.jpg"])
        page.locator.assert_not_called()

    def test_attachment_count(self):
        page = Mock(url=gck.ORIGIN + FORM)
        for files in ([], ["x"]*6):
            with self.assertRaises(ValueError):
                attach(page, files)
        page.locator.assert_not_called()

    def test_date(self):
        self.assertEqual(date_value("2026-12-13","dd.mm.yyyy"),"13.12.2026")
        self.assertEqual(date_value("2026-12-13","yyyy-mm-dd"),"2026-12-13")
