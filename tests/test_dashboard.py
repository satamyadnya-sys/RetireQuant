"""Dashboard regressions, including native Streamlit interaction tests."""
import sys
from pathlib import Path
import unittest
import numpy as np
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dashboard_data import load_saved, metrics_table, depletion_frame,bands_frame,fixed_scenario,sensitivity_frame,experiment

class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.B,cls.S,cls.F,cls.A,cls.V=load_saved()
    def test_baseline(self):
        d=metrics_table(self.B,30)
        np.testing.assert_allclose(d['Funding success (%)'],[43.70,55.71,54.83,55.96])
        self.assertEqual(len(self.S),54)
        self.assertEqual(len(self.A),540)
    def test_horizons_and_cumulative(self):
        for h in (25,30,35,40):
            d=metrics_table(self.B,h).set_index('Strategy')
            c=depletion_frame(self.B,h)
            for k,v in c.groupby('Strategy'):
                self.assertAlmostEqual(v.iloc[-1]['Cash-need shortfall (%)'],d.loc[k,'Cash-need shortfall (%)'])
                self.assertTrue(np.all(np.diff(v['Cash-need shortfall (%)'])>=-1e-9))
        a=bands_frame(self.B)
        self.assertTrue((a.P5<=a.Median).all()&(a.Median<=a.P95).all())
    def test_scenario_filter(self):
        d=fixed_scenario(self.A,'Drev',['S1','S2'])
        self.assertEqual(len(d),60);self.assertEqual(set(d.strategy),{'S1','S2'})
        self.assertEqual(set(d.scenario),{'Drev'})
    def test_sensitivity_filter(self):
        d=sensitivity_frame(self.S,'Hybrid category',['S2'],'success')
        self.assertEqual(len(d),2);self.assertTrue((d.Metric.between(0,100)).all())
    def test_experiment(self):
        args=dict(paths=100,years=15,seed=7)
        a,c,b=experiment(**args)
        aa,cc,bb=experiment(**args)
        self.assertTrue(a.equals(aa) and c.equals(cc) and b.equals(bb))
        self.assertEqual(len(a),3);self.assertEqual(len(c),45)
        self.assertTrue(a['Funding success (%)'].between(0,100).all())
        with self.assertRaises(ValueError):experiment(paths=10000)
        with self.assertRaises(ValueError):experiment(equity=.40)

class AppTests(unittest.TestCase):
    def test_pages_and_controls(self):
        app=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=45).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric),4)
        self.assertEqual(app.metric[0].value,'43.70%')
        app.select_slider(key='overview_horizon').set_value(40).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value,'23.54%')
        app.sidebar.radio[0].set_value('Fixed scenarios').run()
        self.assertFalse(app.exception)
        app.selectbox(key='scenario').set_value('Drev').run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value,'28/30 years')
        app.multiselect(key='scenario_strategies').set_value(['S2']).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric),1)
        for page in ['Monte Carlo','Sensitivity','Methodology & files','Research laboratory']:
            app.sidebar.radio[0].set_value(page).run()
            self.assertFalse(app.exception,page)
        app.selectbox(key='exp_paths').set_value(100)
        app.slider(key='exp_years').set_value(15)
        app.button[0].click().run(timeout=45)
        self.assertFalse(app.exception)
        self.assertTrue(any('Experiment complete' in x.value for x in app.success))
        self.assertEqual(len(app.dataframe),1)

if __name__=='__main__':unittest.main(verbosity=2)
