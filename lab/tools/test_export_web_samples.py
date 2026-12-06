import csv
import gzip
import json
from datetime import datetime, timezone
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

from lab.tools.export_web_samples import EXPECTED, main, match, parse_nginx, parse_suricata, render, write_private


class WebExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.web = self.base / 'nginx.log'
        self.eve = self.base / 'eve.json'
        self.out = self.base / 'out'
        self.reset()

    def reset(self, missing=None, duplicate=False, wrong_status=False, different_ip=False):
        web_lines, eve_lines = [], ['{"event_type":"flow"}']
        for i, row in enumerate(EXPECTED):
            scenario, action, t, method, uri, status = row
            if i == missing:
                continue
            d = datetime.fromisoformat(t.replace('Z', '+00:00'))
            nginx_date = d.strftime('%d/%b/%Y:%H:%M:%S +0000')
            real_ip = '100.64.1.10' if not different_ip or i != 5 else '100.64.1.99'
            web_lines.append(f'{real_ip} - - [{nginx_date}] "{method} {uri} HTTP/1.1" {status} 123 "http://internal.local/cookie?token=secret" "Sensitive-UA" Session:"real-session"')
            eve_event = {
                'timestamp': d.strftime('%Y-%m-%dT%H:%M:%S') + '.353072+0000',
                'event_type': 'http',
                'src_ip': real_ip, 'dest_ip': '100.64.2.20', 'flow_id': 777 if scenario == 'WEB-002' else 888,
                'http': {'http_method': method, 'url': uri,
                         'status': 403 if wrong_status and i == 1 else status,
                         'hostname': 'internal.local', 'http_user_agent': 'Sensitive-UA', 'http_cookie': 'secret'},
                'private_token': 'secret',
            }
            eve_lines.append(json.dumps(eve_event))
        if duplicate:
            web_lines.append(web_lines[0])
        self.web.write_text('\n'.join(web_lines) + '\n', encoding='utf8')
        self.eve.write_text('\n'.join(eve_lines) + '\n', encoding='utf8')
        self.web.chmod(0o600)
        self.eve.chmod(0o600)

    def execute(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main(['--nginx', str(self.web), '--suricata', str(self.eve), '--output-dir', str(self.out)])

    def test_six_requests_and_redaction(self):
        self.assertEqual(self.execute(), 0)
        text = '\n'.join(p.read_text() for p in self.out.iterdir())
        for forbidden in ('100.64.', 'secret', 'Sensitive-UA', 'real-session', 'internal.local'):
            self.assertNotIn(forbidden, text)
        self.assertEqual(len((self.out / 'web-001-002-nginx.log').read_text().splitlines()), 6)
        events = [json.loads(x) for x in (self.out / 'web-001-002-suricata.jsonl').read_text().splitlines()]
        self.assertEqual(len(events), 6)
        self.assertEqual(len(set(e['flow_id'] for e in events[3:])), 1)
        self.assertEqual(len(set(e['flow_id'] for e in events[:3])), 1)
        self.assertNotEqual(events[0]['flow_id'], events[3]['flow_id'])
        self.assertEqual(self.out.stat().st_mode & 0o777, 0o700)
        self.assertTrue(all((p.stat().st_mode & 0o777) == 0o600 for p in self.out.iterdir()))

    def test_post_input_not_made_up(self):
        self.assertEqual(self.execute(), 0)
        with (self.out / 'web-001-002-candidate-matches.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[4]['input_basis'], 'experiment_sequence_only_POST_body_unobserved')
        self.assertIn('NOT_final_ground_truth', rows[4]['validation_scope'])

    def test_missing_request_fails_without_writing(self):
        self.reset(missing=5)
        self.assertEqual(self.execute(), 1)
        self.assertFalse(self.out.exists())

    def test_duplicate_request_fails(self):
        self.reset(duplicate=True)
        self.assertEqual(self.execute(), 1)

    def test_status_disagreement_fails(self):
        self.reset(wrong_status=True)
        self.assertEqual(self.execute(), 1)

    def test_different_clients_fails(self):
        self.reset(different_ip=True)
        self.assertEqual(self.execute(), 1)

    def test_compressed_logs_supported(self):
        compressed_web = self.base / 'web.log.gz'
        compressed_eve = self.base / 'suricata.json.gz'
        with gzip.open(compressed_web, 'wt') as out:
            out.write(self.web.read_text())
        with gzip.open(compressed_eve, 'wt') as out:
            out.write(self.eve.read_text())
        compressed_web.chmod(0o600)
        compressed_eve.chmod(0o600)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = main(['--nginx', str(compressed_web), '--suricata', str(compressed_eve), '--output-dir', str(self.out)])
        self.assertEqual(result, 0)

    def test_duplicate_input_path_rejected(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = main(['--nginx', str(self.web), str(self.web),
                           '--suricata', str(self.eve), '--output-dir', str(self.out)])
        self.assertEqual(result, 1)
        self.assertFalse(self.out.exists())

    def test_symlink_and_shared_mode_rejected(self):
        alias = self.base / 'alias.log'
        alias.symlink_to(self.web)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(['--nginx', str(alias), '--suricata', str(self.eve),
                                   '--output-dir', str(self.out)]), 1)
        self.web.chmod(0o644)
        self.assertEqual(self.execute(), 1)
        self.assertFalse(self.out.exists())

    def test_truncated_gzip_rejected(self):
        path = self.base / 'web.log.gz'
        path.write_bytes(gzip.compress(self.web.read_bytes())[:-5])
        path.chmod(0o600)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = main(['--nginx', str(path), '--suricata', str(self.eve),
                           '--output-dir', str(self.out)])
        self.assertEqual(result, 1)
        self.assertFalse(self.out.exists())

    def test_invalid_utf8_and_malformed_nginx_rejected(self):
        for suffix in (b'\xff\n', b'UNSUPPORTED_PRIVATE_CANARY\n'):
            with self.subTest(suffix=suffix):
                self.reset()
                with self.web.open('ab') as stream:
                    stream.write(suffix)
                self.assertEqual(self.execute(), 1)
                self.assertFalse(self.out.exists())

    def test_invalid_flow_id_rejected_without_type_crash(self):
        rows = [json.loads(x) for x in self.eve.read_text().splitlines()]
        rows[-1]['flow_id'] = []
        self.eve.write_text('\n'.join(json.dumps(x) for x in rows) + '\n')
        self.assertEqual(self.execute(), 1)
        self.assertFalse(self.out.exists())

    def test_git_workspace_rejected(self):
        (self.base / '.git').mkdir()
        self.assertEqual(self.execute(), 1)
        self.assertFalse(self.out.exists())

    def test_changed_input_rejected_before_output(self):
        from lab.tools import export_web_samples as exporter
        real = exporter.parse_nginx
        def changed(paths):
            result = real(paths)
            with self.web.open('a') as stream:
                stream.write('\n')
            return result
        with patch.object(exporter, 'parse_nginx', side_effect=changed):
            self.assertEqual(self.execute(), 1)
        self.assertFalse(self.out.exists())

    def test_partial_output_cleanup_on_write_failure(self):
        import os
        real = os.open
        def fail_second(path, *args, **kwargs):
            if Path(path).name == 'web-001-002-suricata.jsonl':
                raise OSError('PRIVATE_CANARY')
            return real(path, *args, **kwargs)
        with patch('lab.tools.export_web_samples.os.open', side_effect=fail_second):
            with self.assertRaises(OSError):
                write_private(self.out, ['web'], ['eve'], [{'field': 'value'}])
        self.assertFalse(self.out.exists())

    def test_no_output_directory_overwrite(self):
        self.out.mkdir()
        self.assertEqual(self.execute(), 1)


if __name__ == '__main__':
    unittest.main()
