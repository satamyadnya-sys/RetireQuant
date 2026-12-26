"""Phase 5: improvement tests, extra comparison measures and report charts. Money in Rs lakh.
Run:  python run_phase5.py   (about 3-4 minutes).  Needs retire_sim.py, run_phase3.py, run_phase4.py.
"""
import json
import numpy as np
from retire_sim import simulate, FAIL
from run_phase4 import N, generate
from run_phase3 import SCEN

KEYS = ("eq", "debt", "liq", "hyb", "infl")
P = generate(start=.0617)
P7 = generate(seed=7, start=.0617)          # fresh paths to re-check the chosen alternatives


def paths(Q):
    lists = {k: Q[k][:, :30].tolist() for k in KEYS}
    return [{k: v[i] for k, v in lists.items()} for i in range(N)]


BASE, FRESH = paths(P), paths(P7)


def evaluate(kind, data=BASE, expense0=10.0, **kw):
    ok = np.empty(N, bool)
    y15 = np.empty(N, bool)
    real = np.empty(N)
    cut_years = np.zeros(N)
    worst_mult = np.ones(N)
    spent = np.zeros(N)
    for i, p in enumerate(data):
        rows = simulate(kind, p, record=False, expense0=expense0, **kw)
        short = [r[0] >= FAIL for r in rows]
        ok[i] = not any(short)
        y15[i] = any(short[:15])
        real[i] = rows[-1][2]
        if kw.get("guard"):
            m = np.array([r[8] for r in rows])
            funded=np.array([not x for x in short])
            active=np.arange(len(rows)) < (short.index(True) if any(short) else len(rows))
            eligible=m[active]
            cut_years[i] = (eligible < .999).sum()
            worst_mult[i] = eligible.min() if len(eligible) else 1.
            spent[i] = np.mean([r[7] for r in rows])
    out = dict(success=float(ok.mean()), short_by_15=float(y15.mean()),
               real_med=float(np.median(real)), real_p5=float(np.percentile(real, 5)))
    if kw.get("guard"):
        out.update(share_any_cut=float((cut_years > 0).mean()), cut_years_med=float(np.median(cut_years)),
                   avg_actual_spend_share=float(spent.mean()), at_floor=float((worst_mult < 0.801).mean()))
    return out


def behaviour(kind, n=2000):
    """Market swings, worst yearly loss, tax and number of sales, from full records."""
    worst, vol, big, tax, taxreal, trades = [], [], [], [], [], []
    for p in BASE[:n]:
        rows = simulate(kind, p)
        rets, t_tax, t_real, t_trades, years = [], 0.0, 0.0, 0, 0
        for r in rows:
            if r["shortfall"] >= FAIL:
                break
            invested = sum(r["opening"].values()) - sum(r["wd"].values())
            if invested > 1:
                rets.append(sum(r["ret"].values()) / invested)
            t_tax += r["tax"]
            t_real += r["tax"] / r["price"]
            t_trades += sum(v > 1e-6 for v in r["wd"].values()) + sum(abs(v) > 1e-6 for v in r["flow"].values()) // 2
            years += 1
        worst.append(min(rets))
        vol.append(np.std(rets, ddof=1))
        big.append(min(rets) < -0.2)
        tax.append(t_tax)
        taxreal.append(t_real)
        trades.append(t_trades / years)
    return dict(volatility=float(np.median(vol)), worst_year=float(np.median(worst)),
                p_loss_over_20=float(np.mean(big)), tax_med=float(np.median(tax)),
                tax_real_med=float(np.median(taxreal)), trades_per_year=float(np.mean(trades)))


def mix(w):
    return dict(kind="CTRL", eq_weight=w)


ALTS = {
    "alloc": {f"{int(w*100)}% equity": mix(w) for w in (.4, .5, .6, .7, .8, .9)},
    "bucket": {f"{y}-year bucket": dict(kind="S2", bucket=(y*10*3/7, y*10*4/7), bucket_years=y) for y in (3, 5, 7, 10)},
    "rules": {"S2 as specified": dict(kind="S2"), "S2 with resetting profit line": dict(kind="S2", reset_line=True)},
    "guard": {"Strategy 1": dict(kind="S1", guard=True), "Strategy 2": dict(kind="S2", guard=True),
              "70:30 mix": dict(kind="CTRL", guard=True)},
    "shock": {"S1, Rs 15 L bill in year 10": dict(kind="S1", shock=(10, 15)),
              "S2, Rs 15 L bill in year 10": dict(kind="S2", shock=(10, 15)),
              "70:30, Rs 15 L bill": dict(**mix(.7), shock=(10, 15)),
              "70:30, no bill, Rs 10 L reserve": dict(**mix(.7), reserve=10),
              "70:30, Rs 15 L bill, Rs 10 L reserve": dict(**mix(.7), reserve=10, shock=(10, 15))},
}


def proposal(expense0):
    """65:35 rebalanced mix, Rs 10 L emergency reserve inside the Rs 2 crore, spending guardrail."""
    return dict(kind="CTRL", eq_weight=.65, reserve=10, guard=True, expense0=expense0, rebalance_band=0.)


if __name__ == "__main__":
    out = {}
    for group, cases in ALTS.items():
        out[group] = {}
        for label, cfg in cases.items():
            cfg = dict(cfg)
            kind = cfg.pop("kind")
            out[group][label] = {f"{e}": evaluate(kind, expense0=e, **cfg) for e in (8, 10)}
            print(group, label, {e: round(v["success"]*100, 1) for e, v in out[group][label].items()}, flush=True)
    # Monthly redemptions preserve the annual total; annual returns split evenly within years.
    out["swp"] = {k: evaluate(k, expense0=10.,periods=12)["success"] for k in ("S1", "S2")}
    out["proposal"] = {}
    for e in (7, 8, 9, 10):
        cfg = proposal(e)
        kind = cfg.pop("kind")
        out["proposal"][e] = dict(base=evaluate(kind, **cfg), fresh=evaluate(kind, FRESH, **cfg))
        print("proposal", e, out["proposal"][e]["base"], "fresh", out["proposal"][e]["fresh"]["success"], flush=True)
    out["originals_fresh"] = {f"{k}-{e}": evaluate(k, FRESH, expense0=e)["success"]
                              for k in ("S1", "S2", "CTRL") for e in (8, 10)}
    out["behaviour"] = {k: behaviour(k) for k in ("S1", "S2", "CTRL")}
    out["scen_prop"] = {}
    for key, (name, p) in SCEN.items():
        line = {}
        for e in (8, 10):
            cfg = proposal(e)
            kind = cfg.pop("kind")
            rows = simulate(kind, p, **cfg)
            line[e] = dict(years=sum(r["shortfall"] < FAIL for r in rows), real=rows[-1]["real"],
                           cut_years=sum(r["mult"] < .999 for r in rows[:next((i for i,r in enumerate(rows) if r["shortfall"]>=FAIL),len(rows))]))
        for k in ("S1", "S2"):
            rows = simulate(k, p, expense0=8)
            line[f"{k}-8"] = dict(years=sum(r["shortfall"] < FAIL for r in rows), real=rows[-1]["real"])
        out["scen_prop"][key] = line
    json.dump(out, open("phase5.json", "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("swp", "originals_fresh", "behaviour", "scen_prop")}))
