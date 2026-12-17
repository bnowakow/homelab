import unittest
from unittest.mock import MagicMock, Mock, patch
from datetime import datetime, timezone
from draft import cooldown_active, parse_portal_time, photos_match, file_hashes, FORM, date_value, gck, login, attach, choose_street, fill_offence_date, submit_report, report_since, report_from_mail_candidates, same_photo, HistoryError


class PortalTest(unittest.TestCase):
    def test_street_is_typed_before_selecting_suggestion(self):
        page = Mock()
        search = page.locator.return_value.first
        option = page.locator.return_value.filter.return_value.first
        steps = Mock()
        steps.attach_mock(search.fill, "type")
        selected = page.get_by_text.return_value.locator.return_value.locator.return_value.first.filter.return_value
        selected.count.return_value = 0
        steps.attach_mock(option.click, "select")
        choose_street(page, "Opacka")
        self.assertEqual([call[0] for call in steps.mock_calls], ["type", "type", "select"])
        search.fill.assert_called_with("Opacka", timeout=10000)
        self.assertTrue(page.locator.return_value.filter.call_args.kwargs["has_text"].fullmatch("ul. Opacka"))

    def test_street_already_selected_automatically(self):
        page = Mock()
        selected = page.get_by_text.return_value.locator.return_value.locator.return_value.first.filter.return_value
        selected.count.side_effect = [0, 1]
        choose_street(page, "Opacka")
        page.locator.return_value.filter.return_value.first.click.assert_not_called()
        selected.first.wait_for.assert_called_once_with(state="visible", timeout=5000)
        box = page.get_by_text.return_value.locator.return_value.locator.return_value.first
        self.assertTrue(box.filter.call_args.kwargs["has_text"].fullmatch("×\nOpacka"))
        self.assertFalse(box.filter.call_args.kwargs["has_text"].fullmatch("Opacka Dolna"))

    def test_login_uses_shared_verification(self):
        page = Mock()
        with patch.object(gck, "read_credentials", return_value=("example","test")), \
             patch.object(gck, "navigate") as navigate, patch.object(gck, "submit_login") as submit, \
             patch.object(gck, "open_report_list") as verify:
            login(page)
            navigate.assert_called_once_with(page, gck.LOGIN)
            submit.assert_called_once_with(page, ("example", "test"))
            verify.assert_called_once_with(page)

    def test_reconciliation_finds_older_report_with_resized_photos(self):
        page = Mock()
        rows = Mock()
        rows.all.return_value = ["newer", "older"]
        fields = {
            "newer": {"Numer": "20", "Data zgłoszenia": "14.12.2026, 03:25"},
            "older": {"Numer": "10", "Data zgłoszenia": "25.11.2026, 18:52"},
        }
        images = {"20": [b"other"], "10": [b"resized-first", b"second"]}
        pixels = {
            b"first": [0.75, [80] * 32],
            b"resized-first": [0.75, [82] * 32],
        }
        since = datetime(2026, 12, 14, 2, tzinfo=timezone.utc)
        observed = datetime(2026, 11, 25, 17, 11, tzinfo=timezone.utc)
        with patch.object(gck, "report_pages", return_value=[rows]), \
             patch.object(gck, "read_list_fields", side_effect=fields.__getitem__), \
             patch("draft.attachments", side_effect=lambda _page, number: images[number]), \
             patch("draft.photo_signature", side_effect=lambda _canvas, data: pixels[data]):
            self.assertEqual("10", report_since(page, [b"first", b"second"], since, observed))

    def test_mail_candidate_matches_two_recompressed_photos(self):
        page = Mock()
        images = {10: [b"resized-first", b"unrelated"], 20: [b"resized-second", b"resized-first"]}
        pixels = {
            b"first": [0.75, [80] * 32],
            b"resized-first": [0.75, [82] * 32],
            b"second": [1.33, [120] * 32],
            b"resized-second": [1.33, [121] * 32],
            b"unrelated": [1.33, [20] * 32],
        }
        with patch("draft.attachments", side_effect=lambda _page, number: images[number]), \
             patch("draft.photo_signature", side_effect=lambda _canvas, data: pixels[data]), \
             patch("draft.diagnostic"):
            self.assertIsNone(report_from_mail_candidates(page, [b"first", b"second"], [10]))
            self.assertEqual(20, report_from_mail_candidates(page, [b"first", b"second"], [10, 20]))

    def test_reconciliation_does_not_treat_attachment_error_as_no_match(self):
        page = Mock()
        rows = Mock()
        rows.all.return_value = ["row"]
        since = datetime(2026, 12, 14, 2, tzinfo=timezone.utc)
        with patch.object(gck, "report_pages", return_value=[rows]), \
             patch.object(gck, "read_list_fields", return_value={"Numer": "20", "Data zgłoszenia": "14.12.2026, 03:25"}), \
             patch("draft.attachments", side_effect=HistoryError("HTTP 503")):
            with self.assertRaisesRegex(HistoryError, "503"):
                report_since(page, [b"first"], since, since)

    def test_visual_match_rejects_different_framing_and_pixels(self):
        source = [0.75, [80] * 32]
        self.assertFalse(same_photo(source, [1.33, [80] * 32]))
        self.assertFalse(same_photo(source, [0.75, [110] * 32]))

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

    def test_attachments_use_the_portals_file_chooser(self):
        page = MagicMock(url=gck.ORIGIN + FORM)
        page.wait_for_function.return_value.json_value.return_value = "accepted"
        attach(page, ["photo.jpg"])
        page.get_by_role.assert_called_once_with("button", name="wybierz", exact=True)
        self.assertEqual(page.wait_for_function.call_args.kwargs["arg"], ["photo.jpg"])
        self.assertEqual(page.wait_for_function.call_args.kwargs["timeout"], 100000)
        chooser = page.expect_file_chooser.return_value.__enter__.return_value
        chooser.value.set_files.assert_called_once_with(["photo.jpg"], timeout=15000)
        page.wait_for_function.return_value.json_value.return_value = "rejected"
        with self.assertRaisesRegex(ValueError, "odrzucił"):
            attach(page, ["photo.jpg"])

    def test_date(self):
        self.assertEqual(date_value("2026-12-13","dd.mm.yyyy"),"13.12.2026")
        self.assertEqual(date_value("2026-12-13","yyyy-mm-dd"),"2026-12-13")

    def test_submit_confirms_portal_dialog(self):
        page = Mock(url=gck.ORIGIN + FORM)
        submit_report(page)
        page.get_by_role.assert_called_once_with("button", name="Zgłoś", exact=True)
        dialog_text = page.get_by_text.return_value
        dialog_text.wait_for.assert_called_once_with(state="visible", timeout=90000)
        confirm = dialog_text.locator.return_value.get_by_role
        confirm.assert_called_once_with("button", name="Wyślij", exact=True)
        confirm.return_value.click.assert_called_once_with(timeout=10000)

    def test_date_picker_value_is_registered(self):
        page, field = Mock(), Mock()
        field.get_attribute.return_value = None
        field.evaluate.side_effect = ["13.12.2026", True]
        field.input_value.return_value = "13.12.2026"
        with patch("draft.control", return_value=field):
            fill_offence_date(page, "2026-12-13")
        field.fill.assert_not_called()
        field.dispatch_event.assert_called_once_with("change")
        field.blur.assert_called_once()

    def test_exact_cooldown(self):
        dates = ["2026-12-13 22:00:00", "2026-12-12 18:00:00"]
        now = datetime(2026, 12, 13, 22, 5, tzinfo=timezone.utc)
        self.assertFalse(cooldown_active(dates, 65, now))
        self.assertTrue(cooldown_active(dates, 65, now.replace(minute=4, second=59)))
        self.assertTrue(cooldown_active(dates, 90, now))

    def test_portal_date_with_comma_preserves_full_minute(self):
        dates = ["04.12.2026, 20:58 "]
        self.assertTrue(cooldown_active(dates, 65, datetime(2026,12,4,21,3,59,tzinfo=timezone.utc)))
        self.assertFalse(cooldown_active(dates, 65, datetime(2026,12,4,21,4,tzinfo=timezone.utc)))

    def test_report_time_for_reconciling_an_interrupted_draft(self):
        since = datetime(2026,12,14,0,40,tzinfo=timezone.utc)
        self.assertGreaterEqual(parse_portal_time("14.12.2026, 01:45"), since)
        self.assertLess(parse_portal_time("13.12.2026 22:10:00"), since)
        with self.assertRaises(Exception):
            parse_portal_time("wczoraj")

    def test_report_is_recognised_by_its_photos(self):
        self.assertTrue(photos_match(["a","b"],["b","c"]))
        self.assertFalse(photos_match(["a"],["c"]))
        self.assertFalse(photos_match([],["c"]))

    def test_hidden_seconds_and_invalid_dates(self):
        now = datetime(2026, 12, 13, 22, 5, tzinfo=timezone.utc)
        self.assertTrue(cooldown_active(["2026-12-13 22:00"], 65, now))
        self.assertFalse(cooldown_active(["2026-12-13 22:00"], 65, now.replace(minute=6)))
        for dates in ([], ["unreadable"], ["2026-12-13"], ["2026-12-12 22:00", "2026-12-13 22:00"]):
            with self.assertRaises(ValueError):
                cooldown_active(dates, 65, now)
