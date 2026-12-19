"""Standalone tests for this package (fixtures under tests/fixtures)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from unittest import mock

from lithium_systemgroup import (
    AmbiguousBomMatch,
    BomListEntry,
    BomSearchResult,
    InventoryLine,
    NoBomMatch,
    SystemGroupClient,
    SystemGroupClientError,
    SystemGroupError,
    SystemGroupParseError,
    __version__,
    bi_to_hex,
    bom_edit_direct_url,
    bom_edit_url,
    bom_list_direct_url,
    bom_list_url,
    build_hashed_password,
    customer_orders_report_url,
    deterministic_randbelow,
    digit_size_for_modulus,
    encrypted_string,
    entry_bom_number,
    extract_bom_id_from_url,
    extract_export_url_base,
    filter_inventory_lines,
    inventory_quantity,
    list_revisions_for_part,
    load_bom_list_entries,
    match_bom_list_entries,
    match_number_contains,
    match_number_startswith,
    normalize_crm_decimal,
    normalize_order_quantity,
    parse_bom_document,
    parse_bom_list_document,
    parse_bom_list_pager,
    parse_customer_orders_document,
    parse_login_form,
    parse_quantitative_review_document,
    quantitative_review_frame_url,
    resolve_bom_from_list,
    split_bom_code,
    unicode_correct_invalid_characters,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class LoginParseTests(unittest.TestCase):
    def test_parse_login_form_extracts_aspnet_fields(self):
        html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        form = parse_login_form(html)
        self.assertEqual(form.username_name, "txtUsername")
        self.assertEqual(form.password_name, "txtPassword")
        self.assertIn("__VIEWSTATE", form.hidden)
        self.assertTrue(form.uses_rsa_password)
        self.assertEqual(form.rsa_exponent_hex, "010001")
        self.assertEqual(form.session_id, "fixture-session-001")

    def test_parse_login_form_missing_password_raises(self):
        with self.assertRaises(SystemGroupParseError):
            parse_login_form("<html><form><input name='u' type='text'></form></html>")


class RsaLoginTests(unittest.TestCase):
    _N_HEX = (
        "cc175d0a4536caa7ce8b05bb30b8b2da836d9fc82e7bfbd31daadbbbb816b40bcc8fac18"
        "4dbdd85c6ccd763a0c3df10b77a8d6fb54507d13a62b1ddc68420f8d1929551c03485646"
        "bddb24010d37eb92b8280c74eee3e1ad2b1bfb12a4df8733cc6590829619a3ae76ea76ed"
        "627084a6642d91141008b7336fbb59abcb9ccf65"
    )
    _D_HEX = (
        "8848b5ad6d08a88d23e43be0832962ed7dc40f658a7cea6d50ab4e6ded00e41bd8eebbb9"
        "c2f819e9a6121177b3c30d1a5e3e55c8a0c5daafeb4f717244009106b2a7d09fe23625af"
        "55661274814b25cc25d245fb658bf6720cbef7480b3df8b832e23f4bd594ceaee8e4a0d1"
        "84f0d4dc51a25a28a10f9229e953ea1711e34621"
    )
    _E_HEX = "010001"

    def test_unicode_correct_arabic_yeh_keh(self):
        self.assertEqual(
            unicode_correct_invalid_characters("\u064a\u0643"),
            "\u06cc\u06a9",
        )

    def test_encrypted_string_roundtrip_pkcs1(self):
        plaintext = "fixture-session-001--s3cret"
        ct_hex = encrypted_string(
            plaintext,
            exponent_hex=self._E_HEX,
            modulus_hex=self._N_HEX,
            randbelow=deterministic_randbelow(42),
        )
        c_int = int(ct_hex.split()[0], 16)
        n = int(self._N_HEX, 16)
        d = int(self._D_HEX, 16)
        em = pow(c_int, d, n).to_bytes(digit_size_for_modulus(n), "big")
        sep = em.index(0x00, 2)
        self.assertEqual(em[sep + 1 :].decode("utf-8"), plaintext)

    def test_build_hashed_password_uses_session_separator(self):
        ct = build_hashed_password(
            "pw",
            session_id="SID",
            exponent_hex=self._E_HEX,
            modulus_hex=self._N_HEX,
            randbelow=deterministic_randbelow(7),
        )
        c_int = int(ct.split()[0], 16)
        n = int(self._N_HEX, 16)
        d = int(self._D_HEX, 16)
        em = pow(c_int, d, n).to_bytes(digit_size_for_modulus(n), "big")
        sep = em.index(0x00, 2)
        self.assertEqual(em[sep + 1 :].decode("utf-8"), "SID--pw")

    def test_bi_to_hex_groups(self):
        self.assertEqual(bi_to_hex(0), "0000")
        self.assertEqual(bi_to_hex(0xABCD), "abcd")


class BomParseTests(unittest.TestCase):
    def test_parse_html_fixture(self):
        html = (FIXTURES / "bom_edit.html").read_text(encoding="utf-8")
        bom = parse_bom_document(html, content_type="text/html")
        self.assertEqual(bom.bom_id, "39477")
        self.assertEqual(bom.parent_part_number, "500-9001-00")
        self.assertEqual(len(bom.lines), 3)
        self.assertEqual(bom.lines[0].part_number, "200-3333-00")

    def test_parse_json_fixture(self):
        raw = (FIXTURES / "bom_edit.json").read_text(encoding="utf-8")
        bom = parse_bom_document(raw, content_type="application/json")
        self.assertEqual(bom.bom_id, "39477")
        self.assertEqual(len(bom.lines), 2)

    def test_parse_telerik_edit_html_eds_materials(self):
        html = (FIXTURES / "bom_edit_telerik.html").read_text(encoding="utf-8")
        bom = parse_bom_document(html, content_type="text/html")
        self.assertEqual(bom.source, "html-eds-materials")
        self.assertEqual(bom.parent_part_number, "1155F229")
        self.assertEqual(bom.parent_revision, "A2*10-C")
        # Parent description from txtBomPartName («نام کالا»), not txtTitle composite.
        self.assertEqual(bom.parent_description, "فریت اپک انگوب")
        self.assertEqual(len(bom.lines), 3)
        self.assertEqual(bom.lines[0].description, "براکس پنتا (اتی بانک)")

    def test_normalize_crm_decimal(self):
        self.assertEqual(normalize_crm_decimal("70/000000000000000"), "70")
        self.assertEqual(normalize_crm_decimal("10/500"), "10.5")

    def test_empty_document_raises(self):
        with self.assertRaises(SystemGroupParseError):
            parse_bom_document("   ")


class BomListParseTests(unittest.TestCase):
    def test_public_api_exports_bom_search_result(self):
        self.assertTrue(issubclass(BomSearchResult, object))
        self.assertRegex(__version__, r"^0\.2\.(?:[7-9]|\d{2,})|^0\.[3-9]")

    def test_split_bom_code(self):
        # Legacy: no کد کالا — first-/ or whole string.
        self.assertEqual(split_bom_code("1155F229/A2*10-C"), ("1155F229", "A2*10-C"))
        self.assertEqual(split_bom_code("CGM5883"), ("CGM5883", ""))
        # With کد کالا: slash and concatenated PN+rev.
        self.assertEqual(
            split_bom_code("1155F229/A2*10-C", "1155F229"),
            ("1155F229", "A2*10-C"),
        )
        self.assertEqual(
            split_bom_code("2183S914*2-C", "2183S914"),
            ("2183S914", "*2-C"),
        )
        self.assertEqual(split_bom_code("CGM5883", "CGM5883"), ("CGM5883", ""))
        # Missing / mismatched کد کالا.
        self.assertEqual(split_bom_code("1155F229/A2*10-C", ""), ("1155F229", "A2*10-C"))
        self.assertEqual(split_bom_code("1155F229/A2*10-C", None), ("1155F229", "A2*10-C"))
        self.assertEqual(split_bom_code("2183S914*2-C", ""), ("2183S914*2-C", ""))
        self.assertEqual(split_bom_code("1155F229/A2*10-C", "OTHER"), ("OTHER", ""))

    def test_parse_list_html_fixture(self):
        html = (FIXTURES / "bom_list.html").read_text(encoding="utf-8")
        entries = parse_bom_list_document(html, content_type="text/html")
        self.assertEqual(len(entries), 4)
        self.assertEqual(entries[0].bom_id, "39477")
        # Fixture has only «کد BOM» (no کد کالا) — legacy first-/ split.
        self.assertEqual(entries[0].part_number, "500-9001-00")
        self.assertEqual(entries[0].revision, "1")

    def test_parse_telerik_list_json_fixture(self):
        raw = (FIXTURES / "bom_list_telerik.json").read_text(encoding="utf-8")
        entries = parse_bom_list_document(raw, content_type="application/json")
        self.assertEqual(entries[0].part_number, "1155F229")
        self.assertEqual(entries[0].revision, "A2*10-C")
        # Description from PartName («نام کالا»), not Title («عنوان BOM» composite).
        self.assertEqual(entries[0].description, "فریت اپک انگوب")
        # Concatenated Number with no slash: PartCode is PN, tail is revision.
        by_id = {e.bom_id: e for e in entries}
        concat = by_id["39482"]
        self.assertEqual(concat.part_number, "2183S914")
        self.assertEqual(concat.revision, "*2-C")
        self.assertEqual(concat.number, "2183S914*2-C")
        self.assertEqual(entry_bom_number(concat), "2183S914*2-C")
        self.assertEqual(concat.description, "فریت ترانس")
        # Number equals PartCode → empty revision.
        bare = by_id["39484"]
        self.assertEqual(bare.part_number, "CGM5883")
        self.assertEqual(bare.revision, "")
        self.assertEqual(bare.description, "مجموعه مات اپک ابریشمی")

    def test_list_description_prefers_partname_not_title(self):
        """«نام کالا»/PartName wins; Title (desc+PN/rev) is ignored."""
        from lithium_systemgroup.parser import _entry_from_list_mapping

        entry = _entry_from_list_mapping(
            {
                "id": "9",
                "PartCode": "1155F229",
                "PartName": "فریت اپک انگوب",
                "Number": "1155F229/A2*10-C",
                "Title": "فریت اپک 1155F229/A2*10-C",
            }
        )
        self.assertEqual(entry.description, "فریت اپک انگوب")

        nam_header = _entry_from_list_mapping(
            {
                "id": "10",
                "part_number": "X",
                "نام کالا": "نام واقعی",
                "Title": "نام واقعی X/A",
            }
        )
        self.assertEqual(nam_header.description, "نام واقعی")

    def test_entry_prefers_partcode_over_number_slash(self):
        """List rows: کد کالا is PN; Number tail (after PN + optional /) is rev."""
        from lithium_systemgroup.parser import _entry_from_list_mapping

        slash = _entry_from_list_mapping(
            {
                "id": "1",
                "PartCode": "1155F229",
                "Number": "1155F229/A2*10-C",
            }
        )
        self.assertEqual(slash.part_number, "1155F229")
        self.assertEqual(slash.revision, "A2*10-C")

        concat = _entry_from_list_mapping(
            {
                "id": "2",
                "کد کالا": "2183S914",
                "کد BOM": "2183S914*2-C",
            }
        )
        self.assertEqual(concat.part_number, "2183S914")
        self.assertEqual(concat.revision, "*2-C")

        missing = _entry_from_list_mapping(
            {"id": "3", "Number": "500-9001-00/1"}
        )
        self.assertEqual(missing.part_number, "500-9001-00")
        self.assertEqual(missing.revision, "1")

        missing_concat = _entry_from_list_mapping(
            {"id": "4", "bom_code": "2183S914*2-C"}
        )
        self.assertEqual(missing_concat.part_number, "2183S914*2-C")
        self.assertEqual(missing_concat.revision, "")

    def test_match_number_startswith_keeps_concat_and_slash(self):
        """Offline StartsWith helper still uses raw Number; slash not stripped."""
        raw = (FIXTURES / "bom_list_telerik.json").read_text(encoding="utf-8")
        entries = parse_bom_list_document(raw, content_type="application/json")
        slash_hits = match_number_startswith(entries, "1155F229/")
        self.assertEqual([e.bom_id for e in slash_hits], ["39485"])
        concat_hits = match_number_startswith(entries, "2183S914*")
        self.assertEqual([e.bom_id for e in concat_hits], ["39482"])
        # Extra rows must not appear for a precise slash prefix.
        html = (FIXTURES / "bom_list.html").read_text(encoding="utf-8")
        html_entries = parse_bom_list_document(html, content_type="text/html")
        precise = match_number_startswith(html_entries, "500-9001-00/1")
        self.assertEqual([e.bom_id for e in precise], ["39477"])

    def test_match_number_contains_mid_string_and_prefix(self):
        """Contains finds mid-string Part IDs; prefix remains a subset."""
        entries = [
            BomListEntry(
                bom_id="1",
                part_number="APO4762",
                number="APO4762",
                revision="A",
            ),
            BomListEntry(
                bom_id="2",
                part_number="APO4762",
                number="APO4762/B",
                revision="B",
            ),
            BomListEntry(
                bom_id="3",
                part_number="OTHER",
                number="ZZZ9999",
                revision="",
            ),
        ]
        mid = match_number_contains(entries, "4762")
        self.assertEqual([e.bom_id for e in mid], ["1", "2"])
        prefix = match_number_contains(entries, "APO4762")
        self.assertEqual([e.bom_id for e in prefix], ["1", "2"])
        # Strict StartsWith still misses the mid-string query.
        self.assertEqual(match_number_startswith(entries, "4762"), [])
        miss = match_number_contains(entries, "NOPE")
        self.assertEqual(miss, [])

    def test_match_narrows_ambiguous_pn_with_revision(self):
        entries = parse_bom_list_document(
            (FIXTURES / "bom_list.html").read_text(encoding="utf-8")
        )
        hits = match_bom_list_entries(
            entries, part_number="500-9001-00", revision="1"
        )
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].bom_id, "39477")

    def test_resolve_no_match(self):
        with self.assertRaises(NoBomMatch):
            resolve_bom_from_list(
                part_number="999-0000-00",
                list_path=FIXTURES / "bom_list.json",
            )

    def test_resolve_ambiguous(self):
        with self.assertRaises(AmbiguousBomMatch) as ctx:
            resolve_bom_from_list(
                part_number="500-9001-00",
                list_path=FIXTURES / "bom_list.html",
            )
        self.assertEqual(len(ctx.exception.matches), 2)

    def test_list_revisions_for_part(self):
        result = list_revisions_for_part(
            "500-9001-00", list_path=FIXTURES / "bom_list.json"
        )
        self.assertIsInstance(result, BomSearchResult)
        self.assertGreaterEqual(len(result.entries), 2)
        self.assertEqual({r.part_number for r in result.entries}, {"500-9001-00"})
        self.assertFalse(result.truncated)

    def test_list_revisions_contains_mid_string_prefix_and_cap(self):
        """Mid-string Contains, prefix subset, miss, and truncation."""
        entries = [
            BomListEntry(
                bom_id="10",
                part_number="APO4762",
                number="APO4762",
                revision="A",
            ),
            BomListEntry(
                bom_id="11",
                part_number="APO4762",
                number="APO4762/B",
                revision="B",
            ),
            BomListEntry(
                bom_id="12",
                part_number="PRE4762X",
                number="PRE4762X",
                revision="",
            ),
            BomListEntry(
                bom_id="99",
                part_number="OTHER",
                number="ZZZ9999",
                revision="",
            ),
        ]
        mid = list_revisions_for_part("4762", entries=entries)
        self.assertEqual({e.bom_id for e in mid.entries}, {"10", "11", "12"})
        self.assertFalse(mid.truncated)
        prefix = list_revisions_for_part("APO4762", entries=entries)
        self.assertEqual({e.bom_id for e in prefix.entries}, {"10", "11"})
        with self.assertRaises(NoBomMatch):
            list_revisions_for_part("NOPE", entries=entries)
        with self.assertRaises(SystemGroupError):
            list_revisions_for_part("   ", entries=entries)
        capped = list_revisions_for_part("4762", entries=entries, max_results=2)
        self.assertEqual(len(capped.entries), 2)
        self.assertTrue(capped.truncated)
        self.assertEqual(capped.max_results, 2)

        html = (FIXTURES / "bom_list.html").read_text(encoding="utf-8")
        full = list_revisions_for_part("500-9001-00/1", list_html=html)
        self.assertEqual([e.bom_id for e in full.entries], ["39477"])
        self.assertFalse(full.truncated)
        prefix_slash = list_revisions_for_part("500-9001-00/", list_html=html)
        self.assertEqual({e.bom_id for e in prefix_slash.entries}, {"39477", "40001"})
        capped_fixture = list_revisions_for_part(
            "500-9001-00", list_html=html, max_results=1
        )
        self.assertEqual(len(capped_fixture.entries), 1)
        self.assertTrue(capped_fixture.truncated)
        self.assertEqual(capped_fixture.max_results, 1)


class ClientTests(unittest.TestCase):
    def test_build_login_payload(self):
        html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        form = parse_login_form(html)
        client = SystemGroupClient(
            base_url="http://192.168.3.193/",
            username="alice",
            password="secret",
        )
        payload = client.build_login_payload(form)
        self.assertEqual(payload["txtUsername"], "alice")
        self.assertEqual(payload["txtPassword"], "")
        self.assertTrue(payload["hashedPassword"])
        self.assertRegex(payload["hashedPassword"], r"^[0-9a-f]+( [0-9a-f]+)*$")

    def test_urls(self):
        self.assertIn("Shell.aspx", bom_edit_url("http://crm/", 39477))
        self.assertIn("id=39477", bom_edit_direct_url("http://crm/", 39477))
        self.assertIn("EntityName=Bom", bom_list_direct_url("http://crm/"))
        self.assertIn("Shell.aspx", bom_list_url("http://crm/"))

    def test_extract_bom_id_from_url(self):
        self.assertEqual(
            extract_bom_id_from_url(
                "http://crm/Shell.aspx?page=PAC/Engineering/BomPages/Edit.aspx?id=39477"
            ),
            "39477",
        )
        self.assertIsNone(extract_bom_id_from_url("http://example/no-id"))

    def test_credentials_from_env_missing(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(SystemGroupClientError):
                SystemGroupClient()

    def test_login_and_fetch_bom_with_session_mock(self):
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        bom_html = (FIXTURES / "bom_edit.html").read_text(encoding="utf-8")
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        bom_get = mock.Mock(
            status_code=200,
            text=bom_html,
            url="http://crm/Edit.aspx",
            headers={"Content-Type": "text/html"},
        )
        bom_get.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, bom_get]
        session.post.return_value = login_post
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        body, ctype = client.fetch_bom(39477)
        self.assertIn("BomLinesGrid", body)
        self.assertIn("text/html", ctype)

    def test_parse_bom_list_pager_page1(self):
        html = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        pager = parse_bom_list_pager(html)
        self.assertIsNotNone(pager)
        assert pager is not None
        self.assertEqual(pager.current_page, 1)
        self.assertEqual(pager.page_count, 2)
        self.assertTrue(pager.next_enabled)
        self.assertEqual(
            pager.pager_target,
            "lstEntities$Grid$MasterTableView$ctl03$ctl02$Pager",
        )
        self.assertEqual(pager.next_argument, "3")
        self.assertEqual(pager.fields.get("__EVENTVALIDATION"), "ev-page1")

    def test_parse_pager_next_argument_from_itemdata(self):
        from lithium_systemgroup import parse_pager_next_argument

        html = (
            '<div class="EntityListPaging"></div>'
            r'<script>$create({"itemData":[{"value":"First"},{"value":"Previous"},'
            r'{"value":"Pages","templated":true},{"value":"Next"},{"value":"Last"}]});'
            "</script>"
        )
        self.assertEqual(parse_pager_next_argument(html), "3")

    def test_strip_clientstate_updated(self):
        from lithium_systemgroup import strip_clientstate_updated

        fields = {
            "a": '{"x":1,"__Updated":true}',
            "b": '{"__Updated":true}',
            "c": "plain",
            "date": (
                '{"selectedDate":"\\/Date(1774038600000)\\/",'
                '"__Updated":true}'
            ),
        }
        out = strip_clientstate_updated(fields)
        self.assertEqual(out["a"], '{"x":1}')
        self.assertEqual(out["b"], "{}")
        self.assertEqual(out["c"], "plain")
        self.assertEqual(
            out["date"],
            '{"selectedDate":"\\/Date(1774038600000)\\/"}',
        )

    def test_apply_bom_list_async_delta_keeps_pager_target(self):
        from lithium_systemgroup import apply_bom_list_async_delta

        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        panel = (
            '<span id="lstEntities"><div class="EntityListPaging">'
            '<input id="x_cboPage_Input" value="صفحه2" />'
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li>'
            '<li class="rcbItem ">صفحه2</li></ul>'
            '<li class="rtbItem rtbBtn"><a title="بعدی" href="#"></a></li>'
            "</div>"
            '<table class="rgMasterTable"><tr class="rgRow"><td>1</td></tr></table>'
            "</span>"
        )
        delta = (
            "1|#||4|"
            f"{len(panel)}|updatePanel|innerUpdatePanel|{panel}"
            "|0|hiddenField|__EVENTTARGET|"
            "|0|hiddenField|__EVENTARGUMENT|"
            "|0|hiddenField|__VIEWSTATE|"
            "|11|hiddenField|__EVENTVALIDATION|ev-page2-xx"
        )
        merged = apply_bom_list_async_delta(page1, delta)
        pager = parse_bom_list_pager(merged)
        self.assertIsNotNone(pager)
        assert pager is not None
        self.assertEqual(pager.current_page, 2)
        self.assertEqual(
            pager.pager_target,
            "lstEntities$Grid$MasterTableView$ctl03$ctl02$Pager",
        )
        self.assertEqual(pager.fields.get("__EVENTVALIDATION"), "ev-page2-xx")

    def test_parse_bom_list_pager_unicode_escaped_quotes(self):
        # Live CRM $create blobs use \u0027 instead of raw quotes.
        html = (
            '<form action="./List.aspx?EntityName=Bom">'
            '<input type="hidden" name="__EVENTVALIDATION" value="ev" />'
            '<div class="EntityListPaging">'
            '<input id="x_cboPage_Input" value="صفحه1" />'
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li>'
            '<li class="rcbItem ">صفحه3</li></ul>'
            '<li class="rtbItem rtbBtn"><a title="بعدی" href="#"></a></li>'
            "</div>"
            r'<script>$create({_rawPostBackReference:"WebForm_DoPostBackWithOptions('
            r"new WebForm_PostBackOptions(\u0027lstEntities$Grid$MasterTableView$"
            r"ctl03$ctl02$Pager\u0027, \u0027{0}\u0027, true, \u0027{1}\u0027, "
            r'\u0027\u0027, false, true))"});</script>'
            "</form>"
        )
        pager = parse_bom_list_pager(html)
        self.assertIsNotNone(pager)
        assert pager is not None
        self.assertEqual(
            pager.pager_target,
            "lstEntities$Grid$MasterTableView$ctl03$ctl02$Pager",
        )
        self.assertEqual(pager.page_count, 3)

    def test_parse_bom_list_pager_page2_next_disabled(self):
        html = (FIXTURES / "bom_list_page2.html").read_text(encoding="utf-8")
        pager = parse_bom_list_pager(html)
        self.assertIsNotNone(pager)
        assert pager is not None
        self.assertEqual(pager.current_page, 2)
        self.assertEqual(pager.page_count, 2)
        self.assertFalse(pager.next_enabled)

    def test_iter_bom_list_pages_walks_next_postback(self):
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        page2 = (FIXTURES / "bom_list_page2.html").read_text(encoding="utf-8")
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx?ComponentName=SystemGroup.PAC.Engineering&EntityName=Bom",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        next_post = mock.Mock(
            status_code=200,
            text=page2,
            url="http://crm/List.aspx?ComponentName=SystemGroup.PAC.Engineering&EntityName=Bom",
            headers={"Content-Type": "text/html"},
        )
        next_post.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, list_get]
        session.post.side_effect = [login_post, next_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        pages = list(client.iter_bom_list_pages())
        self.assertEqual(len(pages), 2)
        self.assertIn("صفحه1", pages[0][0])
        self.assertIn("صفحه2", pages[1][0])
        # Second session.post is the pager Next (after login post).
        next_call = session.post.call_args_list[1]
        posted = next_call.kwargs.get("data") or next_call.args[1]
        headers = next_call.kwargs.get("headers") or {}
        self.assertEqual(
            posted["__EVENTTARGET"],
            "lstEntities$Grid$MasterTableView$ctl03$ctl02$Pager",
        )
        # Live CRM RadToolBar posts the Next item index, not the string "Next".
        self.assertEqual(posted["__EVENTARGUMENT"], "3")
        self.assertEqual(posted["__ASYNCPOST"], "true")
        self.assertIn("innerUpdatePanel|", posted["scriptManager"])
        self.assertEqual(posted["__EVENTVALIDATION"], "ev-page1")
        self.assertEqual(headers.get("X-MicrosoftAjax"), "Delta=true")

    def test_load_bom_list_entries_merges_pages(self):
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        page2 = (FIXTURES / "bom_list_page2.html").read_text(encoding="utf-8")
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        next_post = mock.Mock(
            status_code=200,
            text=page2,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        next_post.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, list_get]
        session.post.side_effect = [login_post, next_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        entries = load_bom_list_entries(client=client)
        ids = [e.bom_id for e in entries]
        self.assertEqual(ids, ["39477", "40001", "41000", "42000"])

    def test_list_revisions_uses_number_contains_filter_postback(self):
        """Load revisions prefers Number Contains filter over a full catalog walk."""
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        # Inject Number filter textbox the live CRM list exposes.
        page1 = page1.replace(
            '<input type="hidden" name="__EVENTVALIDATION"',
            '<input id="lstEntities_Grid_MasterTableView_ctl02_ctl03_SgTextBox_Number" '
            'name="lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number" '
            'type="text" value="" />'
            '<input type="hidden" name="__EVENTVALIDATION"',
        )
        # Filtered async delta: matching rows only; Next disabled (single page).
        filtered = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        filtered = filtered.replace(
            '<li class="rtbItem rtbBtn">'
            '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
            '<li class="rtbItem rtbBtn rtbDisabled">'
            '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
        ).replace(
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li>'
            '<li class="rcbItem ">صفحه2</li></ul>',
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li></ul>',
        )
        delta = (
            "1|#||4|"
            f"{len(filtered)}|updatePanel|updatePanel|{filtered}"
            "|0|hiddenField|__EVENTTARGET||0|hiddenField|__EVENTARGUMENT|"
        )
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        filter_post = mock.Mock(
            status_code=200,
            text=delta,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/plain"},
        )
        filter_post.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, list_get]
        session.post.side_effect = [login_post, filter_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        result = list_revisions_for_part("500-9001-00", client=client)
        self.assertEqual({r.bom_id for r in result.entries}, {"39477", "40001"})
        self.assertFalse(result.truncated)
        # login POST + Number filter POST — never pager Next.
        self.assertEqual(session.post.call_count, 2)
        filter_call = session.post.call_args_list[1]
        posted = filter_call.kwargs.get("data") or filter_call.args[1]
        self.assertEqual(posted["__EVENTTARGET"], "lstEntities$Grid")
        self.assertIn(
            "FireCommand:lstEntities$Grid$MasterTableView;Filter;Number|?500-9001-00|?Contains",
            posted["__EVENTARGUMENT"],
        )
        self.assertEqual(posted["scriptManager"], "updatePanel|lstEntities$Grid")
        self.assertEqual(
            posted["lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number"],
            "500-9001-00",
        )

    def test_list_revisions_contains_keeps_slash_prefix(self):
        """Part ID with '/' is posted as Number Contains — not split_bom_code'd."""
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        page1 = page1.replace(
            '<input type="hidden" name="__EVENTVALIDATION"',
            '<input id="lstEntities_Grid_MasterTableView_ctl02_ctl03_SgTextBox_Number" '
            'name="lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number" '
            'type="text" value="" />'
            '<input type="hidden" name="__EVENTVALIDATION"',
        )
        filtered = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        filtered = filtered.replace(
            '<li class="rtbItem rtbBtn">'
            '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
            '<li class="rtbItem rtbBtn rtbDisabled">'
            '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
        ).replace(
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li>'
            '<li class="rcbItem ">صفحه2</li></ul>',
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li></ul>',
        )
        delta = (
            "1|#||4|"
            f"{len(filtered)}|updatePanel|updatePanel|{filtered}"
            "|0|hiddenField|__EVENTTARGET||0|hiddenField|__EVENTARGUMENT|"
        )
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        filter_post = mock.Mock(
            status_code=200,
            text=delta,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/plain"},
        )
        filter_post.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, list_get]
        session.post.side_effect = [login_post, filter_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        result = list_revisions_for_part("500-9001-00/", client=client)
        self.assertIsInstance(result, BomSearchResult)
        self.assertEqual(result.query, "500-9001-00/")
        filter_call = session.post.call_args_list[1]
        posted = filter_call.kwargs.get("data") or filter_call.args[1]
        self.assertIn(
            "FireCommand:lstEntities$Grid$MasterTableView;Filter;Number|?500-9001-00/|?Contains",
            posted["__EVENTARGUMENT"],
        )
        self.assertEqual(
            posted["lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number"],
            "500-9001-00/",
        )

    def test_list_revisions_filter_zero_matches_skips_catalog_fallback(self):
        """Path B: parseable filter page, zero Number Contains → NoBomMatch, no walk."""
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        page1 = page1.replace(
            '<input type="hidden" name="__EVENTVALIDATION"',
            '<input id="lstEntities_Grid_MasterTableView_ctl02_ctl03_SgTextBox_Number" '
            'name="lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number" '
            'type="text" value="" />'
            '<input type="hidden" name="__EVENTVALIDATION"',
        )
        # CRM "filtered" page still has rows, but none Contains the query.
        filtered = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        filtered = filtered.replace(
            '<li class="rtbItem rtbBtn">'
            '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
            '<li class="rtbItem rtbBtn rtbDisabled">'
            '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
        ).replace(
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li>'
            '<li class="rcbItem ">صفحه2</li></ul>',
            '<ul class="rcbList"><li class="rcbItem ">صفحه1</li></ul>',
        )
        delta = (
            "1|#||4|"
            f"{len(filtered)}|updatePanel|updatePanel|{filtered}"
            "|0|hiddenField|__EVENTTARGET||0|hiddenField|__EVENTARGUMENT|"
        )
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        filter_post = mock.Mock(
            status_code=200,
            text=delta,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/plain"},
        )
        filter_post.raise_for_status = mock.Mock()
        # If fallthrough ran, more GETs/POSTs would be consumed — keep side_effect short.
        session.get.side_effect = [login_get, list_get]
        session.post.side_effect = [login_post, filter_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        with self.assertRaises(NoBomMatch):
            list_revisions_for_part("ZZZ-NO-SUCH-PART", client=client)
        # login POST + Number filter POST only — no catalog Next fallback.
        self.assertEqual(session.post.call_count, 2)
        self.assertEqual(session.get.call_count, 2)

    def test_list_revisions_rg_no_records_skips_catalog_fallback(self):
        """Path A (trustworthy): rgNoRecords empty miss → NoBomMatch, no walk."""
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        page1 = page1.replace(
            '<input type="hidden" name="__EVENTVALIDATION"',
            '<input id="lstEntities_Grid_MasterTableView_ctl02_ctl03_SgTextBox_Number" '
            'name="lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number" '
            'type="text" value="" />'
            '<input type="hidden" name="__EVENTVALIDATION"',
        )
        # Live CRM empty-miss chrome: rgNoRecords, no rgRow/rgAltRow.
        empty_grid = (
            '<form method="post" action="List.aspx">'
            '<input type="hidden" name="__VIEWSTATE" value="vs" />'
            '<input id="lstEntities_Grid_MasterTableView_ctl02_ctl03_SgTextBox_Number" '
            'name="lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number" '
            'type="text" value="ZZZ-NO-SUCH-PART" />'
            '<div id="EntityListPaging"></div>'
            '<table class="rgMasterTable"><thead></thead><tbody>'
            '<tr class="rgNoRecords"><td colspan="9">'
            "<div>سطری برای نمایش وجود ندارد.</div></td></tr>"
            "</tbody></table>"
            "</form>"
        )
        delta = (
            "1|#||4|"
            f"{len(empty_grid)}|updatePanel|updatePanel|{empty_grid}"
            "|0|hiddenField|__EVENTTARGET||0|hiddenField|__EVENTARGUMENT|"
        )
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        filter_post = mock.Mock(
            status_code=200,
            text=delta,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/plain"},
        )
        filter_post.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, list_get]
        session.post.side_effect = [login_post, filter_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        with self.assertRaises(NoBomMatch):
            list_revisions_for_part("ZZZ-NO-SUCH-PART", client=client)
        # login + filter only — no catalog Next fallback.
        self.assertEqual(session.post.call_count, 2)
        self.assertEqual(session.get.call_count, 2)

    def test_list_revisions_ambiguous_empty_filter_still_falls_through(self):
        """Ambiguous empty (no rgNoRecords) still uses catalog fallback."""
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        page1 = page1.replace(
            '<input type="hidden" name="__EVENTVALIDATION"',
            '<input id="lstEntities_Grid_MasterTableView_ctl02_ctl03_SgTextBox_Number" '
            'name="lstEntities$Grid$MasterTableView$ctl02$ctl03$SgTextBox_Number" '
            'type="text" value="" />'
            '<input type="hidden" name="__EVENTVALIDATION"',
        )
        # Empty grid chrome without rgNoRecords — parse raises (ambiguous).
        empty_grid = (
            '<form method="post" action="List.aspx">'
            '<input type="hidden" name="__VIEWSTATE" value="vs" />'
            '<div id="EntityListPaging"></div>'
            '<table class="rgMasterTable"><thead></thead><tbody></tbody></table>'
            "</form>"
        )
        delta = (
            "1|#||4|"
            f"{len(empty_grid)}|updatePanel|updatePanel|{empty_grid}"
            "|0|hiddenField|__EVENTTARGET||0|hiddenField|__EVENTARGUMENT|"
        )
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        filter_post = mock.Mock(
            status_code=200,
            text=delta,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/plain"},
        )
        filter_post.raise_for_status = mock.Mock()
        # Fallback walk: page1 hits, page2 has no Contains hits; pager ends.
        page2 = (FIXTURES / "bom_list_page2.html").read_text(encoding="utf-8")
        next_post = mock.Mock(
            status_code=200,
            text=page2,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        next_post.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, list_get] + [list_get] * 6
        session.post.side_effect = [login_post, filter_post, next_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        result = list_revisions_for_part("500-9001-00", client=client)
        self.assertEqual({r.bom_id for r in result.entries}, {"39477", "40001"})
        # login + filter + one fallback Next (not a blind empty miss).
        self.assertEqual(session.post.call_count, 3)

    def test_list_revisions_fallback_walk_pages_until_cap_or_end(self):
        """Contains fallback walk keeps paging past miss pages (no StartsWith cluster exit)."""
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        page1 = (FIXTURES / "bom_list_page1.html").read_text(encoding="utf-8")
        # Mid page: no 500-9001-00 hits, but Next still enabled (3-page catalog).
        page2 = (
            (FIXTURES / "bom_list_page2.html")
            .read_text(encoding="utf-8")
            .replace(
                '<ul class="rcbList"><li class="rcbItem ">صفحه1</li>'
                '<li class="rcbItem ">صفحه2</li></ul>',
                '<ul class="rcbList"><li class="rcbItem ">صفحه1</li>'
                '<li class="rcbItem ">صفحه2</li>'
                '<li class="rcbItem ">صفحه3</li></ul>',
            )
            .replace(
                '<li class="rtbItem rtbBtn rtbDisabled">'
                '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
                '<li class="rtbItem rtbBtn">'
                '<a title="بعدی" class="rtbWrap" href="#"><span>Next</span></a></li>',
            )
            .replace(
                '<li class="rtbItem rtbBtn rtbDisabled">'
                '<a title="انتها" class="rtbWrap" href="#"><span>Last</span></a></li>',
                '<li class="rtbItem rtbBtn">'
                '<a title="انتها" class="rtbWrap" href="#"><span>Last</span></a></li>',
            )
        )
        # page3: Next disabled (end of catalog).
        page3 = (
            (FIXTURES / "bom_list_page2.html")
            .read_text(encoding="utf-8")
            .replace("صفحه2", "صفحه3")
            .replace("ev-page2", "ev-page3")
            .replace("41,000", "51,000")
            .replace("41000", "51000")
            .replace("42,000", "52,000")
            .replace("42000", "52000")
        )
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        list_get = mock.Mock(
            status_code=200,
            text=page1,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        list_get.raise_for_status = mock.Mock()
        next_post = mock.Mock(
            status_code=200,
            text=page2,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        next_post.raise_for_status = mock.Mock()
        page3_post = mock.Mock(
            status_code=200,
            text=page3,
            url="http://crm/List.aspx",
            headers={"Content-Type": "text/html"},
        )
        page3_post.raise_for_status = mock.Mock()
        # Number filter fails → full Contains walk. Extra list GETs allowed.
        session.get.side_effect = [login_get] + [list_get] * 6
        session.post.side_effect = [login_post, next_post, page3_post]
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        with mock.patch.object(
            SystemGroupClient,
            "_post_bom_list_part_code_filter",
            side_effect=SystemGroupClientError("no filter"),
        ):
            result = list_revisions_for_part("500-9001-00", client=client)
        self.assertEqual({r.bom_id for r in result.entries}, {"39477", "40001"})
        # login + Next to page2 + Next to page3 (Contains does not stop on miss page).
        self.assertEqual(session.post.call_count, 3)

    def test_customer_orders_report_url_uses_base(self):
        url = customer_orders_report_url("http://crm.example/", "ReportViewer.aspx?x=1")
        self.assertTrue(url.startswith("http://crm.example/"))
        self.assertIn("ReportViewer.aspx", url)

    def test_extract_export_url_base(self):
        html = (FIXTURES / "customer_orders_report.html").read_text(encoding="utf-8")
        base = extract_export_url_base(html)
        self.assertIsNotNone(base)
        self.assertIn("ReportSession=fixtureSession001", base)
        self.assertIn("OpType=Export", base)
        self.assertTrue(base.endswith("Format="))

    def test_fetch_customer_orders_csv_mock(self):
        login_html = (FIXTURES / "login.aspx.html").read_text(encoding="utf-8")
        report_html = (FIXTURES / "customer_orders_report.html").read_text(
            encoding="utf-8"
        )
        csv_text = (FIXTURES / "customer_orders.csv").read_text(encoding="utf-8")
        session = mock.Mock()
        login_get = mock.Mock(
            status_code=200, text=login_html, url="http://crm/Authentication/Login.aspx"
        )
        login_get.raise_for_status = mock.Mock()
        login_post = mock.Mock(
            status_code=200, text="<html>ok</html>", url="http://crm/Default.aspx"
        )
        login_post.raise_for_status = mock.Mock()
        report_get = mock.Mock(
            status_code=200,
            text=report_html,
            url="http://crm/ReportViewer.aspx",
            headers={"Content-Type": "text/html"},
        )
        report_get.raise_for_status = mock.Mock()
        export_get = mock.Mock(
            status_code=200,
            content=csv_text.encode("utf-8-sig"),
            text=csv_text,
            url="http://crm/Reserved.ReportViewerWebControl.axd",
            headers={"Content-Type": "text/csv; charset=utf-8"},
        )
        export_get.raise_for_status = mock.Mock()
        session.get.side_effect = [login_get, report_get, export_get]
        session.post.return_value = login_post
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        body, ctype = client.fetch_customer_orders()
        self.assertIn("شماره_حواله", body)
        self.assertIn("csv", ctype.lower())

    def test_fetch_customer_orders_posts_filter_state(self):
        export_html = (FIXTURES / "customer_orders_report.html").read_text(
            encoding="utf-8"
        )
        session = mock.Mock()
        report_get = mock.Mock(
            status_code=200,
            text=(
                '<form action="./ReportViewer.aspx?PageID=9" method="post">'
                '<input type="hidden" name="__VIEWSTATE" value="" />'
                "</form>"
            ),
            url="http://crm/ReportViewer.aspx?PageID=9",
        )
        report_get.raise_for_status = mock.Mock()
        posted = mock.Mock(
            status_code=200,
            text=export_html,
            url="http://crm/ReportViewer.aspx?PageID=9",
        )
        posted.raise_for_status = mock.Mock()
        export_get = mock.Mock(
            status_code=200,
            content=b"note,code\n",
            url="http://crm/Reserved.ReportViewerWebControl.axd",
            headers={"Content-Type": "text/csv"},
        )
        export_get.raise_for_status = mock.Mock()
        session.get.side_effect = [report_get, export_get]
        session.post.return_value = posted
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        client._logged_in = True
        state = {"expression": {"filterItemName": "ord.Date"}}
        body, ctype = client.fetch_customer_orders(filter_state=state)
        self.assertEqual(body, "note,code\n")
        self.assertIn("csv", ctype.lower())
        self.assertIn("PageID=", session.get.call_args_list[0].args[0])
        posted_data = session.post.call_args.kwargs["data"]
        self.assertEqual(posted_data["__EVENTTARGET"], "reportViewer")
        client_state = posted_data[
            "reportViewer_GenericFilterTemplate_Filter_ord_ClientState"
        ]
        self.assertIn("ord.Date", client_state)

    def test_fetch_customer_orders_escapes_filter_dates(self):
        export_html = (FIXTURES / "customer_orders_report.html").read_text(
            encoding="utf-8"
        )
        session = mock.Mock()
        report_get = mock.Mock(
            status_code=200,
            text=(
                '<form action="./ReportViewer.aspx?PageID=9" method="post">'
                '<input type="hidden" name="__VIEWSTATE" value="" />'
                "</form>"
            ),
            url="http://crm/ReportViewer.aspx?PageID=9",
        )
        report_get.raise_for_status = mock.Mock()
        posted = mock.Mock(
            status_code=200,
            text=export_html,
            url="http://crm/ReportViewer.aspx?PageID=9",
        )
        posted.raise_for_status = mock.Mock()
        export_get = mock.Mock(
            status_code=200,
            content=b"note,code\n",
            url="http://crm/Reserved.ReportViewerWebControl.axd",
            headers={"Content-Type": "text/csv"},
        )
        export_get.raise_for_status = mock.Mock()
        session.get.side_effect = [report_get, export_get]
        session.post.return_value = posted
        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        client._logged_in = True
        state = {
            "expression": {
                "type": "FilterCondition",
                "filterItemName": "ord.Date",
                "operands": [{"value": "/Date(1710979200000)/", "title": "1405/01/01"}],
                "operator": 3,
            }
        }
        client.fetch_customer_orders(filter_state=state)
        client_state = session.post.call_args.kwargs["data"][
            "reportViewer_GenericFilterTemplate_Filter_ord_ClientState"
        ]
        self.assertIn(r"\/Date(1710979200000)\/", client_state)
        self.assertNotIn('"/Date(1710979200000)/"', client_state)


class CustomerOrdersParseTests(unittest.TestCase):
    def test_normalize_order_quantity(self):
        self.assertEqual(normalize_order_quantity("1,000"), "1000")
        self.assertEqual(normalize_order_quantity("15,240"), "15240")
        self.assertEqual(normalize_order_quantity("50"), "50")

    def test_normalize_order_quantity_parenthesized_negative(self):
        self.assertEqual(normalize_order_quantity("(40)"), "-40")
        self.assertEqual(normalize_order_quantity("( 40 )"), "-40")
        self.assertEqual(normalize_order_quantity("(1,000)"), "-1000")
        self.assertEqual(normalize_order_quantity("(40.5)"), "-40.5")
        self.assertEqual(normalize_order_quantity("-40"), "-40")
        self.assertEqual(normalize_order_quantity("40"), "40")
        self.assertEqual(normalize_order_quantity(""), "")

    def test_parse_csv_fixture(self):
        raw = (FIXTURES / "customer_orders.csv").read_text(encoding="utf-8")
        rows = parse_customer_orders_document(raw, content_type="text/csv")
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first.delivery_note_number, "00006607")
        self.assertEqual(first.product_code, "RMJ/001")
        self.assertEqual(first.remaining_quantity, "2")
        self.assertIn("فخار", first.customer_name)
        # Aggregate footer columns must not overwrite line quantities.
        self.assertEqual(first.note_quantity, "50")
        second = rows[1]
        self.assertEqual(second.note_quantity, "1000")
        self.assertEqual(second.remaining_quantity, "980")

    def test_parse_full_delivery_note_csv(self):
        raw = (FIXTURES / "customer_orders_full.csv").read_text(encoding="utf-8")
        rows = parse_customer_orders_document(raw, content_type="text/csv")
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first.delivery_note_number, "00006607")
        self.assertEqual(first.warehouse_delivery_date, "1405/07/22")
        self.assertEqual(first.remaining_quantity, "2")
        self.assertEqual(rows[1].remaining_quantity, "980")
        self.assertEqual(rows[2].remaining_quantity, "0")

    def test_empty_orders_raise(self):
        with self.assertRaises(SystemGroupParseError):
            parse_customer_orders_document("   ")


class QuantitativeReviewTests(unittest.TestCase):
    def test_frame_url_has_pageid_timestamp(self):
        url = quantitative_review_frame_url(
            "http://crm.example/", timestamp_ms=1700000000000
        )
        self.assertIn("QuantitativeReview/Review.aspx", url)
        self.assertIn("PageID=1", url)
        self.assertIn("TimeStamp=1700000000000", url)
        self.assertNotIn("Shell.aspx", url)

    def test_inventory_quantity(self):
        self.assertEqual(inventory_quantity("‎147‏"), 147.0)
        self.assertEqual(inventory_quantity("8,450"), 8450.0)
        self.assertEqual(inventory_quantity(""), 0.0)

    def test_parse_fixture_rows(self):
        html = (FIXTURES / "quantitative_review.html").read_text(encoding="utf-8")
        rows = parse_quantitative_review_document(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].part_code, "ICJ/308")
        self.assertEqual(rows[0].quantity, 147.0)
        self.assertEqual(rows[0].nature, "محصول نهایی")
        self.assertEqual(rows[1].part_code, "503-09")
        self.assertEqual(rows[1].quantity, 8450.0)
        self.assertIn("ICQ", rows[1].title)

    def test_filter_prefixes_and_regex(self):
        html = (FIXTURES / "quantitative_review.html").read_text(encoding="utf-8")
        rows = parse_quantitative_review_document(html)
        products = filter_inventory_lines(rows, code_prefixes=("ICJ/", "RMJ/"))
        self.assertEqual([r.part_code for r in products], ["ICJ/308"])
        raw = filter_inventory_lines(rows, text_regex=r"ICQ|RMS/")
        self.assertEqual([r.part_code for r in raw], ["503-09"])

    def test_pager_parses_from_fixture(self):
        html = (FIXTURES / "quantitative_review.html").read_text(encoding="utf-8")
        pager = parse_bom_list_pager(html)
        self.assertIsNotNone(pager)
        assert pager is not None
        self.assertEqual(pager.current_page, 1)
        self.assertEqual(pager.page_count, 2)
        self.assertTrue(pager.next_enabled)
        self.assertIn("Pager", pager.pager_target or "")

    def test_fetch_quantitative_review_lines_pages(self):
        page1 = (FIXTURES / "quantitative_review.html").read_text(encoding="utf-8")
        # Second page: one more product row, Next disabled.
        page2 = page1.replace("صفحه1", "صفحه2").replace(
            'class="rtbItem rtbBtn"><a title="بعدی"',
            'class="rtbItem rtbBtn rtbDisabled"><a title="بعدی"',
            1,
        ).replace(
            "<td>ICJ/308</td>",
            "<td>ICJ/109</td>",
            1,
        ).replace("‎147‏", "650", 1)

        delta = (
            f"{len('updatePanel|SgUpdatePanel1|' + page2)}"
            f"|updatePanel|SgUpdatePanel1|{page2}"
        )
        login_get = mock.Mock(
            text="<html></html>",
            url="http://crm/Authentication/Login.aspx",
            headers={"Content-Type": "text/html"},
        )
        login_get.raise_for_status = mock.Mock()
        first_get = mock.Mock(
            text=page1,
            url="http://crm/Logistics/InventoryReports/QuantitativeReview/Review.aspx?PageID=1",
            headers={"Content-Type": "text/html"},
        )
        first_get.raise_for_status = mock.Mock()
        next_post = mock.Mock(
            text=delta,
            url="http://crm/Logistics/InventoryReports/QuantitativeReview/Review.aspx?PageID=1",
            headers={"Content-Type": "text/plain"},
        )
        next_post.raise_for_status = mock.Mock()

        session = mock.Mock()
        # login GET happens only if not logged in; we set _logged_in.
        session.get.return_value = first_get
        session.post.return_value = next_post

        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        client._logged_in = True
        lines = client.fetch_quantitative_review_lines(max_pages=5)
        codes = [line.part_code for line in lines]
        self.assertIn("ICJ/308", codes)
        self.assertIn("ICJ/109", codes)
        self.assertTrue(any(isinstance(line, InventoryLine) for line in lines))
        self.assertEqual(session.post.call_args.kwargs["data"]["__EVENTARGUMENT"], "3")
        self.assertIn(
            "SgUpdatePanel1|",
            session.post.call_args.kwargs["data"]["ScriptManager1"],
        )

    def test_discover_store_filter_fields(self):
        from lithium_systemgroup.client import (
            discover_quantitative_review_store_filter_fields,
            store_id_from_quantitative_review_sheet,
            quantitative_review_tab_index,
        )

        html = (FIXTURES / "quantitative_review.html").read_text(encoding="utf-8")
        fields = discover_quantitative_review_store_filter_fields(html)
        self.assertEqual(fields["tab_clientstate"], "tabStrip_ClientState")
        self.assertEqual(fields["store_tab_index"], "1")
        self.assertEqual(fields["part_tab_index"], "4")
        self.assertIn("sheetViewer1_GridSettingsHiddenFieldKey_", fields["store_settings"])
        self.assertEqual(quantitative_review_tab_index(html, "انبار"), 1)
        self.assertEqual(
            store_id_from_quantitative_review_sheet(html, "2002"),
            "1200000000021",
        )
        self.assertEqual(
            store_id_from_quantitative_review_sheet(html, "2001"),
            "1200000000020",
        )

    def test_fetch_quantitative_review_lines_warehouse_filter(self):
        page1 = (FIXTURES / "quantitative_review.html").read_text(encoding="utf-8")
        filtered = page1.replace(
            "هیچ شرطی انتخاب نشده است",
            '<li class="last">انبار: انبار محصول اینکو</li>',
        )

        def panel_delta(html: str) -> str:
            body = f"updatePanel|SgUpdatePanel1|{html}"
            return f"{len(body)}|{body}"

        first_get = mock.Mock(
            text=page1,
            url="http://crm/Logistics/InventoryReports/QuantitativeReview/Review.aspx?PageID=1",
            headers={"Content-Type": "text/html"},
        )
        first_get.raise_for_status = mock.Mock()
        # 1) انبار tab  2) DefaultCommand  3) کالا tab
        posts = [
            mock.Mock(
                text=panel_delta(page1),
                url=first_get.url,
                headers={"Content-Type": "text/plain"},
            ),
            mock.Mock(
                text=panel_delta(filtered),
                url=first_get.url,
                headers={"Content-Type": "text/plain"},
            ),
            mock.Mock(
                text=panel_delta(filtered),
                url=first_get.url,
                headers={"Content-Type": "text/plain"},
            ),
        ]
        for p in posts:
            p.raise_for_status = mock.Mock()

        session = mock.Mock()
        session.get.return_value = first_get
        session.post.side_effect = posts

        client = SystemGroupClient(
            base_url="http://crm/", username="u", password="p", session=session
        )
        client._logged_in = True
        lines = client.fetch_quantitative_review_lines(
            max_pages=1, warehouse_code="2002"
        )
        self.assertEqual(lines[0].part_code, "ICJ/308")
        self.assertEqual(session.post.call_count, 3)
        tab1 = session.post.call_args_list[0].kwargs["data"]
        self.assertEqual(tab1["__EVENTTARGET"], "tabStrip")
        self.assertEqual(tab1["__EVENTARGUMENT"], "1")
        select = session.post.call_args_list[1].kwargs["data"]
        self.assertEqual(select["__EVENTTARGET"], "sheetViewer1")
        self.assertIn('"commandName":"DefaultCommand"', select["__EVENTARGUMENT"])
        self.assertIn("1200000000021", select["__EVENTARGUMENT"])
        tab_part = session.post.call_args_list[2].kwargs["data"]
        self.assertEqual(tab_part["__EVENTTARGET"], "tabStrip")
        self.assertEqual(tab_part["__EVENTARGUMENT"], "4")


if __name__ == "__main__":
    unittest.main()
