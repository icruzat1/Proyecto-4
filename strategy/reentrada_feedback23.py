"""Paired causal tests of the post-stop contradiction; original H1 stays frozen."""
import numpy as np
from numba import njit

from h1_volatilidad_23k import Q, update

@njit(cache=True)
def run(p,mode,trace=False):
    # mode 0 identical to H1; 1 separates post-stop confirmation, 2 every confirmation.
    n=len(p); tape=np.zeros(n if trace else 0,np.uint8)
    cash=10000; shares=order=0; lots=notional=opened_quantity=0
    m=p[0]*Q; s=slow=Q
    ring=np.full(64,p[0],np.int64)
    # Keep average entry price through a full liquidation, the only allowed sale.
    liquidating=False; post_stop=False; next_entry=0
    peak=10000; draw=0.; fills=fees=0
    armed=False; arm_at=-1; arm_low=p[0]; deep=False; stops=0; first_stop=-1; entries_after=0; qtyticks=0; exposed=0.; bought=0
    for t,x in enumerate(p):
        if order>0:
            q=min(order,max(0,cash-5)//x)
            if q:
                if not shares:
                    lots=notional=opened_quantity=0
                    if first_stop>=0:entries_after+=1
                    post_stop=False
                cash-=q*x+5;shares+=q;lots+=1;bought+=1;notional+=q*x;opened_quantity+=q
                fills+=1;fees+=5
        elif order<0:
            q=min(shares,-order)
            if q and cash+q*x>=5:
                shares-=q;cash+=q*x-5;fills+=1;fees+=5
                if shares==0:
                    liquidating=False
                    armed=False
                    if post_stop:next_entry=t+64
        eq=cash+shares*x;peak=max(peak,eq);draw=max(draw,(peak-eq)/peak)
        if t<n-1:
            qtyticks+=int(shares>0);exposed+=shares*x/eq if eq else 0.
        old_m=m;m=update(m,x*Q,6);s=update(s,abs(x*Q-m),6);slow=update(slow,s,8)
        u=max(1,s//Q)
        before8=ring[(t-8)%64];before4=ring[(t-4)%64]
        # Window t-63..t incl.; eight and four ticks back were read before overwrite.
        ring[t%64]=x
        order=0
        if t>=64:
            if shares and not liquidating:
                if (x+3*u)*opened_quantity<=notional or before8-x>=3*u:
                    liquidating=True;post_stop=True;armed=False;stops+=1
                    if first_stop<0:first_stop=t
                elif (x-u-1)*opened_quantity>=notional and x*Q>=m:
                    liquidating=True;post_stop=False;armed=False
            if liquidating and shares:order=-min(63,shares)
            elif t>=next_entry and (not shares or lots<3):
                discounted=2*(m-x*Q)>=3*u*Q and s<2*slow
                add_ok=(not shares) or ((x+u)*opened_quantity<=notional and before8-x<3*u)
                sequential=mode==2 or (mode==1 and post_stop)
                if sequential:
                    if armed and t-arm_at>=64:armed=False
                    if discounted and not armed:
                        armed=True;arm_at=t;arm_low=x;deep=2*(m-x*Q)>=5*u*Q
                    if armed:
                        arm_low=min(arm_low,x)
                        deep=deep or (2*(m-x*Q)>=5*u*Q)
                        confirmed=(x-arm_low>=u and m>=old_m) if post_stop else (2*(x-arm_low)>=u)
                        if t>arm_at and s<2*slow and confirmed and x>before4 and add_ok:
                            q=min(63,max(0,cash-5)//x);order=q if deep else q//2
                            if order:armed=False
                elif discounted and x>before4:
                    low=np.min(ring)
                    confirmed=(x-low>=u and m>=old_m) if post_stop else (2*(x-low)>=u)
                    if confirmed and add_ok:
                        full=2*(m-x*Q)>=5*u*Q;q=min(63,max(0,cash-5)//x)
                        order=q if full else q//2
        if trace:tape[t]=64+order if order>0 else 128-order if order<0 else 0
    return cash+shares*p[-1],draw,fees,fills,tape,first_stop,stops,entries_after,qtyticks,exposed,bought
