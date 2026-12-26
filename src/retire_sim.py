"""RetireQuant V3 educational model. All amounts in INR lakh.
Time convention: month 0 is retirement start; annual review at month 12, 24, ...
An equity lot held >12 model months is long-term; exactly 12 is short-term.
Tax categories/offset order are explicit modelling assumptions, not a tax filing engine.
"""
from collections import deque
from math import isfinite

HYBRIDS={"cons":(.25,False),"baf":(.55,True),"aggr":(.75,True)}
EPS=1e-9
FAIL=.005

def tax_parts(s,st,lt,f=1.0):
    """Nonnegative net gains after loss offsets: ordinary, equity ST, equity LT."""
    s,st,lt=max(0.,s),max(0.,st),max(0.,lt)
    total=s+st+lt
    slab=sum(rate*max(0.,min(s,hi*f)-lo*f) for lo,hi,rate in
             ((4,8,.05),(8,12,.10),(12,16,.15),(16,20,.20),(20,24,.25)))
    slab+=.30*max(0.,s-24*f)
    if total<=12*f: slab=max(0.,slab-.6*f)
    elif st+lt<EPS: slab=min(slab,max(0.,s-12*f))
    # One shared unused basic allowance, ST first, then LT; explicit convention.
    unused=max(0.,4*f-s)
    use=min(unused,st); st-=use; unused-=use
    lt=max(0.,lt-unused-1.25*f)
    sur=.25 if total>200*f else .15 if total>100*f else .10 if total>50*f else 0.
    return slab,.20*st,.125*lt,sur

def tax_due(s,st,lt,f=1.0):
    a,b,c,sur=tax_parts(s,st,lt,f)
    return 1.04*(a*(1+sur)+(b+c)*(1+min(sur,.15)))

class LossLedger:
    """Current-year offsets followed by eligible oldest-first past losses.
    ST losses may offset any modelled capital gain; LT losses only LT.
    Eight subsequent tax years, assuming timely return filing. Offset ordering
    among positive ST categories is a fixed model convention, not optimisation.
    """
    def __init__(self):
        self.st=deque()
        self.lt=deque()
    def settle(self,gains,year):
        s,st,lt=gains
        positive=[max(0.,s),max(0.,st),max(0.,lt)]
        short=max(0.,-s)+max(0.,-st); long=max(0.,-lt)
        for ledger in (self.st,self.lt):
            while ledger and year-ledger[0][0]>8:ledger.popleft()
        def offset(amount,idxs):
            for j in idxs:
                x=min(amount,positive[j]);positive[j]-=x;amount-=x
                if amount<=EPS:break
            return max(0.,amount)
        long=offset(long,(2,))
        short=offset(short,(0,1,2))
        for ledger,idxs in ((self.lt,(2,)),(self.st,(0,1,2))):
            while ledger and any(positive[j]>EPS for j in idxs):
                y,a=ledger[0];left=offset(a,idxs)
                if left<=EPS:ledger.popleft()
                else:ledger[0]=(y,left);break
        if short>EPS:self.st.append((year,short))
        if long>EPS:self.lt.append((year,long))
        return tuple(positive)
    def balances(self):
        return sum(a for _,a in self.st),sum(a for _,a in self.lt)

class Fund:
    """FIFO lots: [units, acquisition NAV, acquisition month]."""
    def __init__(self,amount,equity_taxed):
        self.nav=self.peak=1.;self.units=amount
        self.lots=deque([[amount,1.,0]]) if amount>0 else deque()
        self.equity_taxed=equity_taxed
    @property
    def value(self):return self.units*self.nav
    def buy(self,amount,month):
        if amount>0.:
            if self.nav==0:self.nav=self.peak=1.
            units=amount/self.nav;self.lots.append([units,self.nav,month]);self.units+=units
    def sell(self,amount,month):
        amount=max(0.,min(amount,self.value))
        gain=[0.,0.,0.]
        if amount<=0. or self.nav<=0.:return 0.,gain
        need=amount/self.nav
        while need>1e-12 and self.lots:
            units,cost,bought=self.lots[0];used=min(units,need)
            cat=(2 if month-bought>12 else 1) if self.equity_taxed else 0
            gain[cat]+=used*(self.nav-cost);need-=used;self.units-=used
            if used>=units-1e-12:self.lots.popleft()
            else:self.lots[0][0]=units-used
        self.units=max(0.,self.units)
        return amount,gain
    def grow(self,r):
        if r==-1.:
            # Total loss: write off zero-value units; no realised tax loss claimed.
            self.nav=0.;self.units=0.;self.lots.clear()
        else:self.nav*=1+r
        self.peak=max(self.peak,self.nav)

def _validate(kind,path,expense0,corpus0,reserve,eq_weight,bucket,bucket_years,refill_every,hurdle,periods,band,shock):
    if kind not in ('S1','S2','CTRL'):raise ValueError('Unknown strategy')
    if not all(isfinite(float(x)) for x in (expense0,corpus0,reserve,hurdle,band)):raise ValueError('Nonfinite inputs')
    if corpus0<=0 or expense0<0 or not 0<=reserve<corpus0:raise ValueError('Invalid starting corpus, expense or reserve')
    if eq_weight is not None and (not isfinite(eq_weight) or not 0<=eq_weight<=1):raise ValueError('Equity weight outside [0,1]')
    if len(bucket)!=2 or not all(isfinite(x) and x>=0 for x in bucket) or sum(bucket)>200:raise ValueError('Invalid reference bucket allocation')
    if bucket_years<2 or refill_every<1 or periods not in (1,12) or not 0<=band<=1 or hurdle<=-1:raise ValueError('Invalid review, withdrawal or band setting')
    n=len(path['eq'])
    if n<1:raise ValueError('Empty market path')
    for k in ('eq','debt','liq','infl')+(('hyb',) if 'hyb' in path else ()):
        if len(path[k])!=n:raise ValueError('Path lengths must match')
        if any(not isfinite(float(v)) or v< -1 or (k=='infl' and v<=-1) for v in path[k]):raise ValueError('Invalid market path')
    if shock is not None and (len(shock)!=2 or not 1<=shock[0]<=n or not isfinite(shock[1]) or shock[1]<0):raise ValueError('Invalid emergency shock')

def simulate(kind,path,expense0=10.,hurdle=.10,refill_every=1,hybrid='cons',
             taxes=True,index_tax=True,record=True,eq_weight=None,bucket=(30,40),
             bucket_years=7,reset_line=False,guard=False,shock=None,reserve=0.,
             corpus0=200.,periods=1,rebalance_band=.05):
    """Same V2 investment rules with corrected lot, tax, cash and time bookkeeping.
    bucket is expressed in reference lakh on a 200-lakh base and scaled pro rata.
    Monthly model splits each annual gross return evenly across 12 periods.
    """
    _validate(kind,path,expense0,corpus0,reserve,eq_weight,bucket,bucket_years,refill_every,hurdle,periods,rebalance_band,shock)
    hyb_w,hyb_eq=HYBRIDS[hybrid]
    if kind=='S2':
        scale=(corpus0-reserve)/200.
        funds={'liq':Fund(bucket[0]*scale,False),'hyb':Fund(bucket[1]*scale,hyb_eq),
               'eq':Fund((200.-sum(bucket))*scale,True)}
        weight=None
    else:
        weight={'S1':.5,'CTRL':.7}[kind] if eq_weight is None else eq_weight
        funds={'eq':Fund((corpus0-reserve)*weight,True),'debt':Fund((corpus0-reserve)*(1-weight),False)}
    extra=Fund(reserve,False);ledger=LossLedger()
    expense,price,tax_prev,last_debt_gain,mult=expense0,1.,0.,0.,1.
    line_base,line_t=(200.-sum(bucket))*(corpus0-reserve)/200.,0
    rows=[]
    for t in range(len(path['eq'])):
        re,rd,rl,infl=(path[k][t] for k in ('eq','debt','liq','infl'))
        rh=path['hyb'][t] if 'hyb' in path else hyb_w*re+(1-hyb_w)*rd
        if rh< -1 or not isfinite(rh):raise ValueError('Invalid hybrid return')
        rate={'eq':re,'debt':rd,'liq':rl,'hyb':rh}
        opening={k:f.value for k,f in funds.items()};reserve_open=extra.value
        gains=[0.,0.,0.];flow={k:0. for k in funds};wd=flow.copy();ret=flow.copy()
        if guard and t:
            rate_now=expense*mult/max(EPS,sum(opening.values()))
            if rate_now>.06:mult=max(.8,mult-.1)
            elif rate_now<.04:mult=min(1.,mult+.1)
        shock_need=shock[1]*price if shock and t==shock[0]-1 else 0.
        scheduled=expense*mult; need=scheduled+tax_prev+shock_need
        paid_expense=paid_tax=paid_shock=reserve_wd=reserve_ret=0.
        if periods==1: sub=rate
        else:sub={k:(1+v)**(1/periods)-1 for k,v in rate.items()}
        def sell(f,amount,month):
            cash,g=f.sell(amount,month)
            for j in range(3):gains[j]+=g[j]
            return cash
        for q in range(periods):
            month=t*12+q*(12//periods)
            due_tax=tax_prev if q==0 else 0.
            due_shock=shock_need if q==0 else 0.
            due_exp=scheduled/periods
            # Emergency reserve is first available for designated shock; then fallback.
            shock_cash=sell(extra,due_shock,month) if due_shock else 0.
            reserve_wd+=shock_cash;paid_shock+=shock_cash
            due_shock-=shock_cash
            remaining=due_tax+due_shock+due_exp
            desired={k:0. for k in funds}
            if kind=='S2':
                left=remaining
                for k in ('liq','hyb','eq'):
                    desired[k]=min(max(0.,left),funds[k].value);left-=desired[k]
            else:
                target=remaining*(1-weight) if t==0 else min(remaining,max(0.,last_debt_gain)/periods)
                desired['debt']=min(target,funds['debt'].value)
                desired['eq']=min(remaining-desired['debt'],funds['eq'].value)
                desired['debt']+=min(max(0.,remaining-desired['debt']-desired['eq']),max(0.,funds['debt'].value-desired['debt']))
            cash=0.
            for k,w in desired.items():
                got=sell(funds[k],w,month);wd[k]+=got;cash+=got
            if remaining-cash>EPS and extra.value>0.:
                got=sell(extra,remaining-cash,month);reserve_wd+=got;cash+=got
            x=min(due_tax,cash);paid_tax+=x;cash-=x
            x=min(due_shock,max(0.,cash));paid_shock+=x;cash-=x
            paid_expense+=min(due_exp,max(0.,cash))
            if reset_line and kind=='S2' and desired['eq']>EPS:line_base,line_t=funds['eq'].value,t+1
            for k,f in funds.items():
                before=f.value;f.grow(sub[k]);ret[k]+=f.value-before
            before=extra.value;extra.grow(sub['liq']);reserve_ret+=extra.value-before
        endmonth=(t+1)*12
        def move(src,dst,amount):
            cash=sell(funds[src],amount,endmonth);funds[dst].buy(cash,endmonth)
            flow[src]-=cash;flow[dst]+=cash;return cash
        rules=[];next_expense=expense*(1+infl)
        if kind=='S2':
            if (t+1)%refill_every==0:
                liq,hyb,eq=funds['liq'],funds['hyb'],funds['eq']
                need_years=lambda n:next_expense*sum((1+infl)**m for m in range(n))
                market_ok=re>=0 and eq.nav>=.85*eq.peak
                line=line_base*(1+hurdle)**(t+1-line_t)
                gap=need_years(bucket_years)-liq.value-hyb.value
                if market_ok and eq.value>line and gap>EPS:
                    move('eq','hyb',min(eq.value-line,gap));rules.append('profit booked')
                if liq.value+hyb.value<need_years(min(2,bucket_years-1)) and eq.value>EPS:
                    move('eq','hyb',min(next_expense,eq.value))
                    if reset_line:line_base,line_t=eq.value,t+1
                    rules.append('safety sale')
                if liq.value<need_years(min(3,bucket_years)) and hyb.value>EPS:
                    move('hyb','liq',min(need_years(min(3,bucket_years))-liq.value,hyb.value));rules.append('liquid top-up')
        else:
            last_debt_gain=ret['debt'];eq,debt=funds['eq'],funds['debt'];total=eq.value+debt.value
            if total>EPS and abs(eq.value/total-weight)>rebalance_band+1e-12:
                diff=eq.value-weight*total
                if diff>0:move('eq','debt',diff)
                else:move('debt','eq',-diff)
                rules.append('rebalanced')
        expense_short=max(0.,scheduled-paid_expense);tax_short=max(0.,tax_prev-paid_tax);shock_short=max(0.,shock_need-paid_shock)
        shortfall=expense_short+tax_short+shock_short
        net=ledger.settle(gains,t) if taxes else (0.,0.,0.)
        tax=tax_due(*net,price if index_tax else 1.) if taxes else 0.
        tax_next=tax+tax_short
        closing={k:f.value for k,f in funds.items()};total=sum(closing.values())
        corpus=max(0.,total+extra.value-tax_next)
        startprice=price;price*=1+infl
        direct=closing['eq']/total if total>EPS else -1.
        look=(closing['eq']+hyb_w*closing.get('hyb',0.))/total if total>EPS else -1.
        if record:
            loss_st,loss_lt=ledger.balances()
            rows.append(dict(mult=mult,year=t+1,infl=infl,expense=expense,scheduled_expense=scheduled,expense_paid=paid_expense,expense_shortfall=expense_short,
              prior_tax=tax_prev,tax_paid=paid_tax,tax_shortfall=tax_short,shock_need=shock_need,shock_paid=paid_shock,shock_shortfall=shock_short,
              need=need,shortfall=shortfall,opening=opening,wd=wd,rate=rate,ret=ret,flow=flow,closing=closing,
              reserve_open=reserve_open,reserve_wd=reserve_wd,reserve_ret=reserve_ret,reserve_close=extra.value,
              slab_gain=gains[0],equity_st_gain=gains[1],equity_lt_gain=gains[2],equity_gain=gains[1]+gains[2],
              net_slab=net[0],net_st=net[1],net_lt=net[2],loss_st=loss_st,loss_lt=loss_lt,tax=tax,tax_next=tax_next,
              corpus=corpus,price=price,price_start=startprice,real=corpus/price,direct_share=direct,lookthrough_share=look,rules=', '.join(rules)))
        else:
            rows.append((shortfall,corpus,corpus/price,startprice,look,direct,expense_short,paid_expense/expense if expense>0 else 1.,mult,tax_short,shock_short))
        tax_prev=tax_next;expense=next_expense
    return rows
