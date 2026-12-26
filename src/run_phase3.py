"""Phase 3: fixed scenarios, verification tests, CSV and Excel export.
Run:  python run_phase3.py        (needs retire_sim.py, numpy, openpyxl)
"""
import csv
import numpy as np
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as col
from retire_sim import simulate, tax_due, FAIL

YEARS = 30
KINDS = {"S1": "Strategy 1", "S2": "Strategy 2", "CTRL": "Control 70:30"}


def cycle(cagr, vol):
    z = np.array([0.5, -0.3, -1.6, 1.2, 0.3, -0.8, 1.0, 0.1, -1.1, 0.7])
    z = (z - z.mean()) / z.std()
    return np.tile(np.expm1(np.log1p(cagr) + vol * z), 3)


def path(eq, debt, liq, infl):
    n = len(eq)
    return {"eq": [float(x) for x in eq], "debt": [debt] * n, "liq": [liq] * n, "infl": [infl] * n}


base = cycle(.11, .16)
D = np.r_[[-.35, -.10, .30, .20, .15], base[:25]]
E = np.r_[[.02, -.06, .08, -.03, .05, -.08, .10, .01], base[:22]]
SCEN = {
    "A": ("Optimistic", path(cycle(.13, .12), .070, .065, .05)),
    "B": ("Moderate", path(base, .065, .060, .06)),
    "C": ("Pessimistic", path(cycle(.08, .18), .060, .055, .075)),
    "D": ("Early crash", path(D, .065, .060, .06)),
    "E": ("Stagnation", path(E, .065, .060, .06)),
    "Drev": ("D reversed (late crash)", path(D[::-1], .065, .060, .06)),
}


# ---------- verification ----------
def verify(results):
    close=lambda a,b,tol=1e-6:abs(a-b)<=tol
    n=0
    for rows in results.values():
        for i,r in enumerate(rows):
            for k in r["opening"]:
                o,w,g,fl,c=(r[field][k] for field in ("opening","wd","ret","flow","closing"))
                assert close(c,o-w+g+fl) and c>-1e-6
                assert close(g,(o-w)*r["rate"][k])
                if i:assert close(o,rows[i-1]["closing"][k])
                n+=1
            assert close(sum(r["flow"].values()),0)
            assert close(r["reserve_close"],r["reserve_open"]-r["reserve_wd"]+r["reserve_ret"])
            assert close(sum(r["wd"].values())+r["reserve_wd"]+r["shortfall"],r["need"])
            assert close(r["corpus"],max(0,sum(r["closing"].values())+r["reserve_close"]-r["tax_next"]))
            assert close(r["shortfall"],r["expense_shortfall"]+r["tax_shortfall"]+r["shock_shortfall"])
    print(f"PASS ledger: {n} fund-years")
    flat=path([0.]*30,0.,0.,0.)
    for k in KINDS:assert sum(r["shortfall"]<FAIL for r in simulate(k,flat))==20
    print("PASS zero returns and inflation: 20 funded years")
    same=path([.11]*30,.11,.11,.06);same["hyb"]=[.11]*30
    exact,x=200.,10.
    for _ in range(30):exact=max(0.,exact-x)*1.11;x*=1.06
    for k in KINDS:assert close(simulate(k,same,taxes=False)[-1]["corpus"],exact)
    print(f"PASS annuity formula: {exact:.2f} lakh")

FIELDS=("year","infl","expense","scheduled_expense","expense_paid","expense_shortfall","prior_tax","tax_paid","tax_shortfall","shock_need","shock_paid","shock_shortfall","need","shortfall","reserve_open","reserve_wd","reserve_ret","reserve_close","slab_gain","equity_st_gain","equity_lt_gain","net_slab","net_st","net_lt","loss_st","loss_lt","tax","tax_next","corpus","price","real","direct_share","lookthrough_share","rules")
def flatrow(k,kind,r):
    line={"scenario":k,"strategy":kind,**{field:r[field] for field in FIELDS}}
    for fund in ("eq","debt","liq","hyb"):
        for item in ("opening","wd","rate","ret","flow","closing"):
            line[f"{fund}_{item}"]=r[item].get(fund,None)
    return line

def export_csv(results):
    lines=[flatrow(k,kind,r) for (k,kind),rows in results.items() for r in rows]
    with open("retirement_phase3_annual.csv","w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(lines[0]));w.writeheader();w.writerows(lines)
    return lines

def export(results,lines):
    # Snapshot workbook: Python owns the dated-lot and loss-ledger calculations.
    wb=Workbook();summary=wb.active;summary.title="Summary"
    summary.append(["Scenario","Strategy","Years cash need fully funded","Final real corpus (lakh)","Final nominal corpus (lakh)","Expense shortfall (lakh)","Tax accrued (lakh)"])
    for (k,kind),rows in results.items():
        summary.append([SCEN[k][0],KINDS[kind],sum(r["shortfall"]<FAIL for r in rows),rows[-1]["real"],rows[-1]["corpus"],sum(r["expense_shortfall"] for r in rows),sum(r["tax"] for r in rows)])
    a=wb.create_sheet("Notes")
    for row in [("V3 snapshot","Python calculations; values are not live editable formulas."),("Units","INR lakh; inflation and allocations stored as decimal fractions."),("Tax","Lot age ST/LT, eligible loss ledger, simplified rules and annual timing."),("Success","Annual cash-need shortfall below 0.005 lakh (Rs 500)."),("Reproduce","Change assumptions in Python and rerun the scripts.")]:a.append(row)
    for (k,kind),rows in results.items():
        ws=wb.create_sheet(f"{k}_{kind}");flat=[flatrow(k,kind,r) for r in rows]
        ws.append(list(flat[0]));[ws.append(list(x.values())) for x in flat];ws.freeze_panes="D2"
    for ws in wb:
        for c in ws[1]:c.font=Font(bold=True,color="FFFFFF");c.fill=PatternFill("solid",fgColor="233B50")
        for i,c in enumerate(ws[1],1):ws.column_dimensions[col(i)].width=min(40,max(14,len(str(c.value))+3))
        if ws.title!="Notes":ws.freeze_panes=ws.freeze_panes or "C2"
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value,float):c.number_format="0.0000"
    wb.save("retirement_phase3.xlsx")

if __name__=="__main__":
    results={(k,kind):simulate(kind,p) for k,(_,p) in SCEN.items() for kind in KINDS}
    verify(results);lines=export_csv(results);export(results,lines)
    for (k,kind),rows in results.items():print(k,kind,sum(r["shortfall"]<FAIL for r in rows),round(rows[-1]["real"],3))
