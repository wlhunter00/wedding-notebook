"""Privacy boundaries and import preservation, using synthetic names only."""
import tempfile
import unittest
import base64
import json
from pathlib import Path
from zipfile import ZipFile

from bs4 import BeautifulSoup
import guest_list
from import_guests import read_workbook, write_private_seed

ROOT = Path(__file__).parent


class GuestListTest(unittest.TestCase):
    def test_duplicate_config_keys_cannot_hide_a_credential_in_the_raw_file(self):
        # The old last-key-wins parser accepted this and copied every raw byte.
        raw = '{"url":"","key":"sb_secret_example","key":"","login":""}'
        guest_list.validate_public_config(json.loads(raw))
        with self.assertRaisesRegex(ValueError, 'Repeated guest configuration keys'):
            guest_list.parse_public_config(raw)
        self.assertEqual(guest_list.parse_public_config('{"url":"","key":"","login":""}'), dict(url='', key='', login=''))

    def test_public_configuration_rejects_privileged_keys_and_extra_fields(self):
        guest_list.validate_public_config(dict(url='', key='', login=''))
        config = dict(url='https://example-project.supabase.co', key='sb_publishable_example', login='planner@example.test')
        guest_list.validate_public_config(config)
        jwt = lambda role: 'header.' + base64.urlsafe_b64encode(json.dumps({'role': role}).encode()).decode().rstrip('=') + '.signature'
        guest_list.validate_public_config(config | {'key': jwt('anon')})
        for invalid in [config | {'key': 'sb_secret_example'}, config | {'key': jwt('service_role')}, config | {'password': 'sample'}, config | {'url': 'http://example-project.supabase.co'}]:
            with self.assertRaises(ValueError):
                guest_list.validate_public_config(invalid)

    def test_public_page_is_only_a_locked_shell(self):
        doc = BeautifulSoup((ROOT / 'dist/guests/index.html').read_text(), 'html.parser')
        self.assertIsNotNone(doc.select_one('#guest-workspace[hidden]'))
        self.assertEqual(doc.select_one('#guest-rows').get_text(), '')
        self.assertEqual(doc.select_one('#guest-password')['type'], 'password')
        self.assertIsNone(doc.select_one('#guest-lock-title.source-heading'))
        self.assertIsNotNone(doc.select_one('script[type="module"][src="/assets/guests.js"]'))
        self.assertEqual(doc.select_one('meta[name="robots"]')['content'], 'noindex,nofollow')
        self.assertIn('connect-src', doc.select_one('meta[http-equiv="Content-Security-Policy"]')['content'])
        self.assertIn("form-action 'none'", doc.select_one('meta[http-equiv="Content-Security-Policy"]')['content'])
        for form in doc.select('#guest-app form'):
            self.assertEqual(form.get('method'), 'post')
        self.assertIsNotNone(doc.select_one('nav a[href="/guests/"][aria-current]'))
        for name in ('first_name', 'last_name', 'is_child'):
            self.assertIsNotNone(doc.select_one(f'#guest-editor [name="{name}"]'))
        for select in ('#guest-section', '#guest-editor select[name="section"]'):
            self.assertEqual(doc.select_one(f'{select} option[value="will_family_friends"]').text, 'Will family friends')

    def test_workbook_is_never_a_public_build_input(self):
        self.assertNotIn('import_guests', (ROOT / 'build.py').read_text())
        self.assertNotIn('.xlsx', (ROOT / 'build.py').read_text())
        for base in ('dist', 'docs'):
            self.assertFalse(list((ROOT / base).rglob('*.xlsx')))
        js = (ROOT / 'static/guests.js').read_text()
        self.assertNotIn('localStorage', js)
        self.assertNotIn('sessionStorage', js)
        self.assertNotIn('innerHTML', js)

    def test_spreadsheet_is_a_separate_locked_shell_with_the_same_privacy_policy(self):
        for base, prefix in [('dist', ''), ('docs', '/wedding-notebook')]:
            doc = BeautifulSoup((ROOT / base / 'guests/sheet/index.html').read_text(), 'html.parser')
            self.assertIsNotNone(doc.select_one('#sheet-workspace[hidden]'))
            self.assertEqual(doc.select_one('#sheet-rows').get_text(), '')
            self.assertEqual(doc.select_one('#sheet-table').parent.get('id'), 'sheet-scroll')
            self.assertIsNone(doc.select_one('#sheet-scroll .scroll'))
            self.assertEqual(doc.select_one('#sheet-review').get_text(), '')
            self.assertEqual(doc.select_one('#guest-password')['type'], 'password')
            self.assertIsNotNone(doc.select_one(f'script[type="module"][src="{prefix}/assets/guest-sheet.js"]'))
            self.assertIsNotNone(doc.select_one(f'a[href="{prefix}/guests/"]'))
            self.assertEqual(doc.select_one('meta[name="robots"]')['content'], 'noindex,nofollow')
            self.assertIn("form-action 'none'", doc.select_one('meta[http-equiv="Content-Security-Policy"]')['content'])
            self.assertEqual(doc.select_one('#guest-unlock')['method'], 'post')
            self.assertEqual(doc.select_one('#sheet-section option[value="will_family_friends"]').text, 'Will family friends')
        for name in ['guest-sheet.js', 'guest-sheet-model.mjs']:
            code = (ROOT / 'static' / name).read_text()
            for forbidden in ['localStorage', 'sessionStorage', 'innerHTML']:
                self.assertNotIn(forbidden, code)

    def test_import_preserves_unassigned_and_duplicate_names(self):
        sheet = '''<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>
          <row r="1"><c r="A1" t="inlineStr"><is><t>Name</t></is></c></row>
          <row r="2"><c r="A2" t="inlineStr"><is><t>Example Person</t></is></c><c r="B2"><v>1</v></c></row>
          <row r="3"><c r="A3" t="inlineStr"><is><t>Example Person</t></is></c><c r="B3"><v>2</v></c><c r="C3" t="inlineStr"><is><t>B</t></is></c></row>
          </sheetData></worksheet>'''
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input.xlsx'
            with ZipFile(source, 'w') as book:
                book.writestr('xl/worksheets/sheet2.xml', sheet)
                for number in (3, 4):
                    book.writestr(f'xl/worksheets/sheet{number}.xml', sheet.replace('Example Person', ''))
            rows = read_workbook(source)
            self.assertEqual(len(rows), 2)
            self.assertEqual([row['tier'] for row in rows], ['', 'B'])
            self.assertEqual([row['people'] for row in rows], [1, 2])
            self.assertNotEqual(rows[0]['source_key'], rows[1]['source_key'])
            with self.assertRaises(ValueError):
                write_private_seed(source, ROOT / 'content/private-seed.json')


if __name__ == '__main__':
    unittest.main()
