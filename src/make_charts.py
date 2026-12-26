import sys, json; sys.path.insert(0,'.')
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from run_phase3 import SCEN
from retire_sim import simulate
C={"S1":"#1f77b4","S2":"#d62728","CTRL":"#2ca02c"}; L={"S1":"Strategy 1","S2":"Strategy 2","CTRL":"70:30 control"}
yr=range(1,31); R={k:{s:simulate(k,SCEN[s][1]) for s in SCEN} for k in C}
def save(fig,n):
    fig.tight_layout(); fig.savefig(f"{n}.png",dpi=110); plt.close(fig)
def style(a,t,y="Rs lakh"):
    a.set(title=t,xlabel="Year",ylabel=y); a.grid(alpha=.25); a.legend(fontsize=8)
fig,ax=plt.subplots(1,2,figsize=(11,4))
for k in C:
    ax[0].plot(yr,[r["corpus"] for r in R[k]["B"]],color=C[k],label=L[k]); ax[1].plot(yr,[r["real"] for r in R[k]["B"]],color=C[k],label=L[k])
style(ax[0],"Portfolio value, moderate scenario"); style(ax[1],"Same, in today's money"); save(fig,"fig1_value")
fig,a=plt.subplots(figsize=(9,3.8))
for s,lab,i in (("A","Optimistic (5%)",.05),("B","Moderate (6%)",.06),("C","Pessimistic (7.5%)",.075)):
    a.plot(yr,[10*(1+i)**t for t in range(30)],label=lab)
style(a,"Annual expense needed by inflation rate"); save(fig,"fig2_expense")
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,k,keys,labs in ((ax[0],"S1",("eq","debt"),("Equity","Debt")),(ax[1],"S2",("eq","hyb","liq"),("Equity","Hybrid","Liquid"))):
    v=np.array([[r["closing"][x] for r in R[k]["B"]] for x in keys]); tot=v.sum(0); sh=np.where(tot>0,100*v/np.maximum(tot,1e-9),0)
    n=int((tot>1).sum()); a.stackplot(range(1,n+1),sh[:,:n],labels=labs,alpha=.85); a.set_xlim(1,30); a.set_ylim(0,100)
    a.set(title=f"{L[k]}: allocation, moderate scenario",xlabel="Year",ylabel="%"); a.legend(fontsize=8,loc="lower left")
save(fig,"fig3_allocation")
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,s,t in ((ax[0],"D","Crash in years 1-2"),(ax[1],"Drev","Same returns reversed")):
    for k in C: a.plot(yr,[r["real"] for r in R[k][s]],color=C[k],label=L[k])
    style(a,t,"Today's Rs lakh")
save(fig,"fig4_crash")
B=json.load(open("phase4_base.json")); final=np.load("phase4_final_real.npy")
fig,ax=plt.subplots(1,2,figsize=(11,4))
edges=[-1,0.01,50,100,200,400,800,1e12]; names=["0","up to 50","50-100","100-200","200-400","400-800","800+"]
for j,k in enumerate(C):
    h=np.histogram(final[j],bins=edges)[0]/100
    ax[0].bar(np.arange(7)+(j-1)*.27,h,.27,color=C[k],label=L[k])
    ax[1].plot(range(1,41),100*np.array(B["depletion"][k]),color=C[k],label=L[k])
ax[0].set_xticks(range(7),names,fontsize=8); ax[0].set(title="Monte Carlo: money left after 30 years",xlabel="Today's Rs lakh",ylabel="% of paths"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.25,axis="y")
style(ax[1],"Cumulative cash-need shortfall","%"); save(fig,"fig5_montecarlo")
print("ok")
