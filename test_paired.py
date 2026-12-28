import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import paired


class PairedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a, self.b = (Path(temp.name) / f for f in ('a', 'b'))
        self.header = 'task_id,cost,passed,critical,group\n'
        self.a.write_text('\ufeff' + self.header + 'SECRET,1,1,0,A\nb,3,0,0,B\n')
        self.b.write_text(self.header + 'b,1,1,0,B\nSECRET,0.1,0,0,A\n')

    def run_cli(self, *flags, paths=None, status=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = paired.main([*map(str, paths or (self.a, self.b)), '--fix', '5', *flags])
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(code, status, err.getvalue())
        self.assertNotIn('SECRET', out.getvalue() + err.getvalue())
        return out.getvalue()

    def test_invoices(self):
        d = Path(__file__).parent / 'examples'
        paths = (d / 'current.csv', d / 'candidate.csv')
        result = self.run_cli('--extra', '0.50', '--guard', paths=paths, status=1)
        self.assertEqual(result, (d / 'result.md').read_text())
        self.assertIn('USD 13.04', self.run_cli(paths=paths))

    def test_equal_pass_count_masks_regression(self):
        report = self.run_cli('--extra', '0.50', '--guard')
        self.assertIn('Regressions | 1', report)
        self.assertIn('Recoveries | 1', report)
        self.assertIn('Net savings | USD 2.40', report)
        self.run_cli('--guard', '--extra', '2.9', status=1)
        self.run_cli('--guard', '--extra', '3', status=1)

    def test_critical_failure_on_both_runs(self):
        self.a.write_text(self.header + 'a,1,0,1,X\n')
        self.b.write_text('task_id,cost,passed\na,.1,0\n')
        report = self.run_cli('--guard', status=1)
        self.assertIn('Regressions | 0', report)
        self.assertIn('Critical candidate failures | 1', report)

    def test_reject_ambiguous_inputs(self):
        raw = self.b.read_text()
        for value in ('', self.header, raw + 'b,1,1,0,B\n',
                      raw.replace('b,1', 'c,1'), raw.replace('0,A', '0,C'),
                      raw.replace('0,A', ',A'), raw.replace('0.1', 'NaN'),
                      raw.replace('0.1', ''), raw.replace('0.1', '-1'),
                      raw.replace('b,1', 'b,1,1'), raw.replace('0.1,0', '0.1,maybe'),
                      raw.replace('critical', 'cost'), raw.replace('SECRET', '')):
            with self.subTest(length=len(value)):
                self.b.write_text(value)
                self.run_cli(status=2)

    def test_bad_assumptions_and_invalid_bytes(self):
        for val in ('-1', 'Infinity', '1e2', '1000001', '0.0000000000001'):
            self.run_cli('--extra', val, status=2)
        self.a.write_bytes(b'\xff')
        self.run_cli(status=2)

    def test_exact_small_costs_and_quoted_ids(self):
        self.a.write_text('task_id,cost,passed\n"x,y",.000000000009,pass\n')
        self.b.write_text('task_id,cost,passed\n"x,y",.000000000008,pass\n')
        self.assertIn('USD 0.000000000001', self.run_cli('--guard'))
