import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from fetch_macro import align, build, read_optional
import tempfile


class DataTests(unittest.TestCase):
    def test_publication_lag_and_expiry(self):
        s = pd.Series([100.], index=pd.to_datetime(['2025-01-08']))
        idx = pd.date_range('2025-01-08', '2025-01-22', freq='B')
        a = align(s, idx, 2, 10)
        self.assertTrue(pd.isna(a.loc['2025-01-09', 'value']))
        self.assertEqual(a.loc['2025-01-10', 'value'], 100.)
        self.assertTrue(pd.isna(a.iloc[-1].value))

    def test_build(self):
        idx = pd.date_range('2024-01-01', '2025-06-01', freq='B')
        w = idx[idx.day_of_week == 2]
        s = lambda x: pd.Series(x, index=idx, dtype=float)
        raw = {
            'sp500': s(5000), 'vix': s(20), 'ust10y': s(4), 'ust2y': s(3),
            'hySpread': s(3.5), 'bei10y': s(2), 'dxy': s(100), 'wti': s(70),
            'move': s(90), 'nfci': s(-.25), 'real10y': s(2), 'sofr': s(4.01),
            'iorb': s(4), 'walcl': pd.Series(7000000., index=w),
            'tga': pd.Series(500000., index=w), 'rrp': s(100)
        }
        opt = {'putCallRaw': (s(.8), idx), 'earningsYield': (s(5), idx)}
        data = build(raw, opt, {}, 1, end='2025-06-01')
        r = data['rows'][-1]
        self.assertAlmostEqual(r['v']['netLiquidityAbs'], 6.4)
        self.assertAlmostEqual(r['v']['netLiquidity'], 0)
        self.assertEqual(r['v']['curve10y2y'], 100)
        self.assertEqual(r['v']['putCall'], .8)
        self.assertEqual(r['v']['erp'], 1)
        self.assertLessEqual(r['m']['netLiquidity'][1], r['date'])
        self.assertIn('naaim', r['v'])
        self.assertAlmostEqual(r['v']['naaim'], 64.4)

    def test_missing_week(self):
        s = pd.Series([1., 3.], index=pd.to_datetime(['2025-01-08', '2025-01-22']))
        a = align(s, pd.date_range('2025-01-08', '2025-01-22', freq='B'), 2, 7)
        self.assertTrue(pd.isna(a.loc['2025-01-20', 'value']))

    def test_optional_csv_rejects_future_leak(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.csv'
            p.write_text('date,available_date,value\n2025-01-03,2025-01-02,0.9\n')
            with self.assertRaises(ValueError):
                read_optional(p)


if __name__ == '__main__':
    unittest.main()
