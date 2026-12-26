"""Phase 4: Monte Carlo (10,000 paths) and sensitivity analysis. Money in Rs lakh.

Run everything:  python run_phase4.py            (about 5-6 minutes on one core)
Or in stages:    python run_phase4.py base | sens | report
Needs retire_sim.py, numpy, matplotlib, openpyxl.
"""
import csv, json, sys
import numpy as np
from retire_sim import simulate, FAIL

N, TMAX, SEED = 10000, 40, 42
KINDS = ("S1", "S2", "CTRL")
TRI = np.array([-13.4,-15.0,5.3,76.6,13.0,38.6,41.9,56.8,-51.3,77.6,19.2,-23.8,29.4,8.1,32.9,-3.0,4.4,30.3,4.6,13.5,16.1,25.6,5.7,21.3,10.1,11.9])/100
CPI = np.array([4.01,3.78,4.30,3.81,3.77,4.25,5.80,6.37,8.35,10.88,11.99,8.91,9.48,10.02,6.67,4.91,4.95,3.33,3.94,3.73,6.62,5.13,6.70,5.65,4.95,2.40])/100
HYB = {"cons": (.25, .011), "baf": (.55, .015), "aggr": (.75, .024)}   # equity share, extra noise
P_CRASH, MC, SC = 0.08, np.log(0.70), 0.15


def generate(seed=SEED, eq=.11, vol=.20, infl=.06, start=None, passthrough=False,
             model="crash", hybrid="cons"):
    """Same random draws for every case with the same seed, so cases differ only by the setting."""
    if not all(np.isfinite(x) for x in (eq, vol, infl)) or eq <= -1 or vol <= 0 or infl <= -1:
        raise ValueError("Invalid market assumptions")
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((N, TMAX, 4))
    u = rng.random((N, TMAX))
    zh = rng.standard_normal((N, TMAX))
    idx = rng.integers(0, len(TRI), (N, TMAX))
    ze, zd, zp = z[..., 0], z[..., 1], z[..., 3]
    zl = 0.4 * zd + np.sqrt(1 - 0.4 ** 2) * z[..., 2]          # debt-liquid correlation 0.4

    m = np.log1p(eq)
    mn = (m - P_CRASH * MC) / (1 - P_CRASH)
    variance = (vol**2 - P_CRASH * (SC**2 + (MC - m)**2) - (1 - P_CRASH) * (mn - m)**2) / (1 - P_CRASH)
    if model == "crash" and variance < 0: raise ValueError("Volatility too low for crash mixture")
    sn = np.sqrt(max(0.,variance))
    crash = u < P_CRASH
    if model == "crash":
        re = np.expm1(np.where(crash, MC + SC * ze, mn + sn * ze))
    elif model == "normal":
        re = np.expm1(m + vol * ze)
    elif model == "boot":
        re = TRI[idx]
    else:                                                       # reshuffled, rescaled to base
        lr = np.log1p(TRI)
        re = np.expm1(m + vol * ((lr - lr.mean()) / lr.std())[idx])

    shift = (infl - .06) if passthrough else 0.0
    d, l = .065 + shift, .060 + shift
    rd = np.expm1(np.log1p(d) + .0175 / (1 + d) * zd)
    rl = np.expm1(np.log1p(l) + .0125 / (1 + l) * zl)

    if model.startswith("boot"):
        inf = CPI[idx]
    else:
        inf = np.empty((N, TMAX))
        prev = np.full(N, infl if start is None else start)
        for t in range(TMAX):
            prev = np.maximum(0.0, infl + 0.6 * (prev - infl) + 0.016 * zp[:, t])
            inf[:, t] = prev
    w, noise = HYB[hybrid]
    hyb = w * re + (1 - w) * rd + noise * zh
    return {"eq": re, "debt": rd, "liq": rl, "hyb": hyb, "infl": inf, "crash": crash}


def run(kind, P, T=30, **kw):
    lists = {k: P[k][:, :T].tolist() for k in ("eq", "debt", "liq", "hyb", "infl")}
    out = np.empty((N, T, 11))
    for i in range(N):
        out[i] = simulate(kind, {k: v[i] for k, v in lists.items()}, record=False, **kw)
    return {"short": out[..., 0], "corpus": out[..., 1], "real": out[..., 2],
            "price_start": out[..., 3], "eqshare": out[..., 4], "direct_share":out[...,5], "expense_short":out[...,6], "paid_ratio":out[...,7], "mult":out[...,8], "tax_short":out[...,9], "shock_short":out[...,10]}


def metrics(o, T=30, expense0=10.0):
    failed_year = o["short"][:, :T] >= FAIL
    fail = failed_year.any(axis=1)
    final, real = o["corpus"][:, T-1], o["real"][:, T-1]
    real_short = (o["expense_short"][:, :T] / o["price_start"][:, :T]).sum(axis=1)
    pct = lambda a, q: float(np.percentile(a, q))
    m = dict(success=float(1 - fail.mean()), depleted=float(fail.mean()),
             final_p5=pct(final, 5), final_med=pct(final, 50), final_p95=pct(final, 95),
             real_p5=pct(real, 5), real_med=pct(real, 50), real_p95=pct(real, 95),
             erosion_any=float((o["real"][:, :T] < 100).any(axis=1).mean()),
             erosion_y15=float((o["real"][:, 14] < 100).mean()),
             erosion_end=float((real < 100).mean()),
             first_fail_median=None, years_short=0.0, unpaid_share=0.0,
             expense_funding_success=float(1-(o["expense_short"][:,:T]>=FAIL).any(axis=1).mean()),
             tax_shortfall_any=float((o["tax_short"][:,:T]>=FAIL).any(axis=1).mean()))
    if fail.any():
        first = failed_year[fail].argmax(axis=1) + 1
        m["first_fail_median"] = float(np.median(first))
        m["years_short"] = float(failed_year[fail].sum(axis=1).mean())
        # unpaid spending as a share of all planned spending (today's money), failed paths only
        m["unpaid_share"] = float(real_short[fail].mean() / (expense0 * T))
    return m


def stage_base():
    P = generate(start=.0617)
    lr = np.log1p(P["eq"][:, :30])
    check = dict(eq_cagr_median=float(np.median(np.expm1(lr.mean(axis=1)))), eq_logsd=float(lr.std()),
                 p_below_20=float((P["eq"] < -.2).mean()), p_below_40=float((P["eq"] < -.4).mean()),
                 infl_mean=float(P["infl"].mean()), infl_sd=float(P["infl"].std()),
                 corr_debt_liq=float(np.corrcoef(P["debt"].ravel(), P["liq"].ravel())[0, 1]),
                 corr_eq_debt=float(np.corrcoef(P["eq"].ravel(), P["debt"].ravel())[0, 1]))
    res = {k: run(k, P, TMAX) for k in KINDS}
    s2 = res["S2"]["eqshare"][:, :30]
    matched = float(s2[s2 >= 0].mean())
    res["MATCH"] = run("CTRL", P, TMAX, eq_weight=matched)
    direct=res["S2"]["direct_share"][:,:30]
    out = {"check": check, "matched_weight": matched, "matched_direct_weight":float(direct[direct>=0].mean()), "metrics": {}, "horizon": {}, "depletion": {}, "bands": {}}
    ok = {}
    for k, o in res.items():
        out["metrics"][k] = metrics(o)
        out["horizon"][k] = {T: metrics(o, T) for T in (25, 30, 35, 40)}
        out["depletion"][k] = np.maximum.accumulate(o["short"] >= FAIL, axis=1).mean(axis=0).tolist()
        out["bands"][k] = np.percentile(o["real"][:, :30], [5, 50, 95], axis=0).tolist()
        ok[k] = ~(o["short"][:, :30] >= .005).any(axis=1)
    np.save("phase4_final_real.npy", np.stack([res[k]["real"][:, 29] for k in KINDS]))

    a, b = ok["S1"], ok["S2"]
    out["paired"] = dict(both=float((a & b).mean()), only_s1=float((a & ~b).mean()),
                         only_s2=float((~a & b).mean()), neither=float((~a & ~b).mean()))
    early = np.expm1(np.log1p(P["eq"][:, :5]).mean(axis=1))
    edges = np.percentile(early, [0, 20, 40, 60, 80, 100])
    out["quintiles"] = []
    for q in range(5):
        mask = (early >= edges[q]) & (early <= edges[q+1])
        out["quintiles"].append(dict(low=float(edges[q]), high=float(edges[q+1]),
                                     **{k: float(ok[k][mask].mean()) for k in ok}))
    hit = P["crash"][:, :3].any(axis=1)
    out["early_crash"] = {lab: dict(share=float(mask.mean()), **{k: float(ok[k][mask].mean()) for k in ok})
                          for lab, mask in (("crash in years 1-3", hit), ("no crash in years 1-3", ~hit))}

    booked = safety = down = years = 0
    for i in range(1000):
        rows = simulate("S2", {k: P[k][i, :30].tolist() for k in ("eq", "debt", "liq", "hyb", "infl")})
        for r in rows:
            if r["shortfall"] >= FAIL:
                break
            booked += "booked" in r["rules"]
            if "safety" in r["rules"]:
                safety += 1
                down += r["rate"]["eq"] < 0
    out["s2_rules"] = dict(booked=booked/1000, safety=safety/1000, safety_down=down/1000)

    out["seeds"] = {}
    for seed in (7, 123):
        Q = generate(seed=seed, start=.0617)
        out["seeds"][seed] = {k: metrics(run(k, Q))["success"] for k in KINDS}
    json.dump(out, open("phase4_base.json", "w"))


# (group, label, generator settings, simulation settings, strategies)
S2 = ("S2",)
CASES = [
    ("Inflation (debt returns fixed)", "4%", dict(infl=.04), {}, KINDS),
    ("Inflation (debt returns fixed)", "8%", dict(infl=.08), {}, KINDS),
    ("Inflation (debt returns move too)", "4%", dict(infl=.04, passthrough=True), {}, KINDS),
    ("Inflation (debt returns move too)", "8%", dict(infl=.08, passthrough=True), {}, KINDS),
    ("Starting expense", "Rs 6 L", {}, dict(expense0=6), KINDS),
    ("Starting expense", "Rs 7 L", {}, dict(expense0=7), KINDS),
    ("Starting expense", "Rs 8 L", {}, dict(expense0=8), KINDS),
    ("Starting expense", "Rs 12 L", {}, dict(expense0=12), KINDS),
    ("Equity return", "9%", dict(eq=.09), {}, KINDS),
    ("Equity return", "13%", dict(eq=.13), {}, KINDS),
    ("Equity volatility", "16%", dict(vol=.16), {}, KINDS),
    ("Equity volatility", "26%", dict(vol=.26), {}, KINDS),
    ("Profit-booking hurdle", "8%", {}, dict(hurdle=.08), S2),
    ("Profit-booking hurdle", "12%", {}, dict(hurdle=.12), S2),
    ("Refill frequency", "every 2 years", {}, dict(refill_every=2), S2),
    ("Refill frequency", "every 3 years", {}, dict(refill_every=3), S2),
    ("Hybrid category", "balanced advantage", dict(hybrid="baf"), dict(hybrid="baf"), S2),
    ("Hybrid category", "aggressive", dict(hybrid="aggr"), dict(hybrid="aggr"), S2),
    ("Tax limits", "frozen", {}, dict(index_tax=False), KINDS),
    ("Market model", "no crash years", dict(model="normal"), {}, KINDS),
    ("Market model", "reshuffled 2000-25", dict(model="boot"), {}, KINDS),
    ("Market model", "reshuffled, scaled to 11%", dict(model="boot_scaled"), {}, KINDS),
]


def stage_sens():
    out = []
    for group, label, gen, sim, kinds in CASES:
        gen = dict(gen)
        if "infl" not in gen:
            gen["start"] = .0617
        P = generate(**gen)
        for k in kinds:
            m = metrics(run(k, P, **sim), expense0=sim.get("expense0", 10.0))
            out.append(dict(group=group, case=label, strategy=k, **m))
        print(group, label, {r["strategy"]: round(r["success"] * 100, 1) for r in out[-len(kinds):]}, flush=True)
    json.dump(out, open("phase4_sens.json", "w"))


def stage_report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    B, S = json.load(open("phase4_base.json")), json.load(open("phase4_sens.json"))
    names = {"S1": "Strategy 1", "S2": "Strategy 2", "CTRL": "Control 70:30",
             "MATCH": f"Matched control {B['matched_weight']:.0%} equity"}
    colors = {"S1": "#1f77b4", "S2": "#d62728", "CTRL": "#2ca02c", "MATCH": "#9467bd"}
    rows = [dict(group="Base", case="base", strategy=k, **m) for k, m in B["metrics"].items()]
    rows += [dict(group="Retirement length", case=f"{T} years", strategy=k, **m)
             for k, h in B["horizon"].items() for T, m in h.items() if T != "30"]
    rows += S
    with open("retirement_phase4_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    wb = Workbook()
    bold, head = Font(name="Arial", bold=True), PatternFill("solid", fgColor="D9E1F2")

    def sheet(title, header, data, formats):
        ws = wb.create_sheet(title)
        ws.append(header)
        for c in ws[1]:
            c.font, c.fill, c.alignment = bold, head, Alignment(wrap_text=True, vertical="top")
        for line in data:
            ws.append(line)
        for row in ws.iter_rows(min_row=2):
            for c, fmt in zip(row, formats):
                c.font, c.number_format = Font(name="Arial"), fmt
        for i in range(len(header)):
            ws.column_dimensions[chr(65 + i)].width = 30 if i < 2 else 15
        ws.freeze_panes = "C2"

    wb.remove(wb.active)
    keys = ["success", "depleted", "final_p5", "final_med", "final_p95", "real_p5", "real_med", "real_p95",
            "erosion_any", "erosion_y15", "erosion_end", "first_fail_median", "years_short", "unpaid_share", "expense_funding_success", "tax_shortfall_any"]
    labels = ["Success", "Cash-need failure", "Final P5", "Final median", "Final P95", "Real P5", "Real median", "Real P95",
              "Below Rs 1 cr (real) ever", "Below in year 15", "Below at end", "Median first short year",
              "Avg years short (failed)", "Unpaid share of spending (cash-need failed)", "Expense funding success", "Any tax shortfall"]
    pct, num = "0.0%", "#,##0"
    fm = ["General", "General", pct, pct] + [num]*6 + [pct]*3 + ["0", "0.0", pct, pct, pct]
    sheet("All results", ["Test", "Setting / strategy"] + labels,
          [[r["group"], f"{r['case']} - {names[r['strategy']]}"] + [r[k] for k in keys] for r in rows], fm)
    sheet("Depletion by year", ["Year", "-"] + [names[k] for k in B["depletion"]],
          [[t+1, None] + [B["depletion"][k][t] for k in B["depletion"]] for t in range(TMAX)],
          ["0", "General"] + [pct]*4)
    sheet("Early returns", ["5-year equity CAGR from", "to"] + [names[k] for k in KINDS] + [names["MATCH"]],
          [[q["low"], q["high"]] + [q[k] for k in KINDS] + [q["MATCH"]] for q in B["quintiles"]], [pct]*6)
    notes = [[k, json.dumps(B[k])] for k in ("check", "paired", "early_crash", "s2_rules", "seeds", "matched_weight")]
    sheet("Checks and diagnostics", ["Item", "Value"], notes, ["General", "General"])
    wb.save("retirement_phase4.xlsx")

    fig, ax = plt.subplots(2, 2, figsize=(15, 11))
    final = np.load("phase4_final_real.npy")
    bins = np.linspace(0, 1000, 41)
    for i, k in enumerate(KINDS):
        ax[0, 0].hist(np.minimum(final[i], 999), bins=bins, histtype="step", lw=1.8, color=colors[k], label=names[k])
    ax[0, 0].set(title="Money left after 30 years (today's Rs lakh; last bar = 1,000 or more)", ylabel="Paths")
    for k, v in B["depletion"].items():
        ax[0, 1].plot(range(1, TMAX+1), np.array(v)*100, color=colors[k], label=names[k])
    ax[0, 1].set(title="Cumulative cash-need failure by year", xlabel="Year", ylabel="%")
    for k in ("S1", "S2"):
        lo, med, hi = B["bands"][k]
        ax[1, 0].plot(range(1, 31), med, color=colors[k], label=f"{names[k]} median")
        ax[1, 0].fill_between(range(1, 31), lo, hi, color=colors[k], alpha=.15)
    ax[1, 0].set(title="Corpus in today's Rs lakh: median and 5th-95th percentile", xlabel="Year", ylim=(0, 800))
    base = B["metrics"]
    groups = {}
    for r in S:
        if r["group"] != "Market model":
            groups.setdefault(r["group"].split(" (")[0], {}).setdefault(r["strategy"], []).append(r["success"])
    groups["Retirement length"] = {k: [B["horizon"][k][T]["success"] for T in ("25", "40")] for k in KINDS}
    order = sorted(groups, key=lambda g: max(groups[g]["S2"]+[base["S2"]["success"]]) - min(groups[g]["S2"]+[base["S2"]["success"]]))
    for y, g in enumerate(order):
        for k, off in (("S1", -.18), ("S2", .18)):
            vals = groups[g].get(k, []) + [base[k]["success"]]
            ax[1, 1].barh(y + off, (max(vals)-min(vals))*100, left=min(vals)*100, height=.34, color=colors[k],
                          label=names[k] if y == len(order)-1 else None)
    ax[1, 1].set_yticks(range(len(order)), order)
    ax[1, 1].set(title="Range of success chance across tested settings", xlabel="% of paths funding all years")
    for a in ax.ravel():
        a.legend(fontsize=8)
        a.grid(alpha=.25)
    fig.tight_layout()
    fig.savefig("retirement_phase4_charts.png", dpi=120)

    print(json.dumps({k: B[k] for k in ("check", "matched_weight", "paired", "early_crash", "s2_rules", "seeds")}, indent=1))
    for k, m in B["metrics"].items():
        print(k, {a: (round(v, 3) if v is not None else v) for a, v in m.items()})
    print("horizon", {k: {T: round(m["success"]*100, 1) for T, m in h.items()} for k, h in B["horizon"].items()})
    print("quintiles", [{k: round(v, 3) for k, v in q.items()} for q in B["quintiles"]])


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("base", "all"):
        stage_base()
    if stage in ("sens", "all"):
        stage_sens()
    if stage in ("report", "all"):
        stage_report()
