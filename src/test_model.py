"""Focused verification for V3, runnable with python -m unittest test_model -v."""
import unittest
from retire_sim import Fund,LossLedger,simulate,tax_due,FAIL
from run_phase3 import path,SCEN,KINDS,verify
from run_phase4 import generate

class TestV3(unittest.TestCase):
    def test_fifo_and_holding_period(self):
        f=Fund(100,True);f.grow(.20);f.buy(60,12)
        cash,g=f.sell(144,24)
        self.assertAlmostEqual(cash,144);self.assertAlmostEqual(g[2],20);self.assertAlmostEqual(g[1],0)
        self.assertAlmostEqual(f.value,36)
        f=Fund(100,True);f.grow(.1)
        self.assertAlmostEqual(f.sell(110,12)[1][1],10)
        f=Fund(100,True);f.grow(.1)
        self.assertAlmostEqual(f.sell(110,13)[1][2],10)
    def test_tax_cases(self):
        for s,l,want in [(3,3,.0975),(10,0,0),(14,0,.936),(12.2,0,.208),(10,5,.9035),(0,5,0)]:
            self.assertAlmostEqual(tax_due(s,0,l),want,places=4)
        self.assertAlmostEqual(tax_due(0,5,0),.208)
        self.assertAlmostEqual(tax_due(4,5,5),1.5275)
    def test_loss_eligibility_and_expiry(self):
        a=LossLedger();self.assertEqual(a.settle((0,0,-2),0),(0,0,0))
        self.assertEqual(a.settle((1,2,0),1),(1,2,0))
        self.assertEqual(a.settle((0,0,3),8),(0,0,1))
        b=LossLedger();b.settle((-3,0,0),0)
        self.assertEqual(b.settle((1,1,1),8),(0,0,0))
        c=LossLedger();c.settle((-3,0,0),0)
        self.assertEqual(c.settle((1,1,1),9),(1,1,1))
        d=LossLedger();self.assertEqual(d.settle((-1,2,-2),0),(0,1,0))
        self.assertEqual(d.balances(),(0,2))
    def test_zero_returns(self):
        flat=path([0.]*30,0.,0.,0.)
        for k in KINDS:
            for periods in (1,12):
                r=simulate(k,flat,periods=periods)
                self.assertEqual(sum(x['shortfall']<FAIL for x in r),20)
    def test_configurable_corpus(self):
        r=simulate('S2',path([0.]*30,0.,0.,0.),corpus0=100)
        self.assertAlmostEqual(sum(r[0]['opening'].values()),100)
        self.assertEqual(sum(x['shortfall']<FAIL for x in r),10)
    def test_monthly_cash_ledger_and_annuity(self):
        p=path([.11]*2,.11,.11,0.)
        q=(1.11)**(1/12);expected=200
        for _ in range(24):expected=(expected-10/12)*q
        for k in KINDS:
            r=simulate(k,p,taxes=False,periods=12)
            self.assertAlmostEqual(r[-1]['corpus'],expected)
            self.assertAlmostEqual(sum(x['expense_paid'] for x in r),20)
            for x in r:
                self.assertAlmostEqual(sum(x['wd'].values())+x['reserve_wd']+x['shortfall'],x['need'])
                for f in x['opening']:
                    self.assertAlmostEqual(x['closing'][f],x['opening'][f]-x['wd'][f]+x['ret'][f]+x['flow'][f])
    def test_reserve_shock_and_priority(self):
        p=path([0.]*2,0.,0.,0.)
        r=simulate('CTRL',p,corpus0=20,reserve=5,expense0=10,shock=(1,8),taxes=False)
        x=r[0];self.assertAlmostEqual(x['shock_paid'],8);self.assertAlmostEqual(x['expense_paid'],10);self.assertAlmostEqual(x['reserve_wd'],5)
        self.assertAlmostEqual(sum(x['wd'].values())+x['reserve_wd']+x['shortfall'],x['need'])
        self.assertAlmostEqual(r[1]['expense_shortfall'],8)
    def test_rebalance_exact_vs_band(self):
        p=path([.11,.11],.065,.06,.06)
        a=simulate('CTRL',p,eq_weight=.65,reserve=10,guard=True,rebalance_band=0.)
        b=simulate('CTRL',p,eq_weight=.65,reserve=10,guard=True)
        self.assertAlmostEqual(a[0]['direct_share'],.65)
        self.assertNotAlmostEqual(b[0]['direct_share'],.65)
    def test_lookthrough(self):
        x=simulate('S2',path([0.],0.,0.,0.),expense0=0)[0]
        self.assertAlmostEqual(x['direct_share'],.65)
        self.assertAlmostEqual(x['lookthrough_share'],.70)
    def test_total_loss_and_bad_inputs(self):
        r=simulate('S1',path([-1,0],0,0,0))
        self.assertTrue(all(x['corpus']>=0 for x in r))
        with self.assertRaises(ValueError):simulate('S1',path([-1.1],0,0,0))
        with self.assertRaises(ValueError):simulate('S1',path([0.],0,0,0),corpus0=0)
        with self.assertRaises(ValueError):generate(vol=.001)
    def test_fixed_scenario_ledger(self):
        verify({(s,k):simulate(k,p) for s,(_,p) in SCEN.items() for k in KINDS})
if __name__=='__main__':unittest.main(verbosity=2)
