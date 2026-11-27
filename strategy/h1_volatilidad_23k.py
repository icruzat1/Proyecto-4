"""Frozen interpretation of H1 from the external review Nov 23, before scoring.
p[t] is the only observation; trade for the next quote, Q12 average and dispersion.
Simulation reference, not a measured FPGA image. No parameters fit to prices.
"""
import numpy as np
from numba import njit

Q=4096

@njit(cache=True)
def update(old,target,shift):
    # Symmetric truncation toward zero avoids the signed-right-shift bias.
    gap=target-old
    return old+(gap>>shift if gap>=0 else -((-gap)>>shift))


@njit(cache=True)
def run(p,trace=False):
    n=len(p); tape=np.zeros(n if trace else 0,np.uint8)
    cash=10000; shares=order=0; lots=notional=opened_quantity=0
    m=p[0]*Q; s=slow=Q
    ring=np.full(64,p[0],np.int64)
    # Keep average entry price through a full liquidation, the only allowed sale.
    liquidating=False; post_stop=False; next_entry=0
    peak=10000; draw=0.; fills=fees=0
    for t,x in enumerate(p):
        if order>0:
            q=min(order,max(0,cash-5)//x)
            if q:
                if not shares:
                    lots=notional=opened_quantity=0
                    post_stop=False
                cash-=q*x+5;shares+=q;lots+=1;notional+=q*x;opened_quantity+=q
                fills+=1;fees+=5
        elif order<0:
            q=min(shares,-order)
            if q and cash+q*x>=5:
                shares-=q;cash+=q*x-5;fills+=1;fees+=5
                if shares==0:
                    liquidating=False
                    if post_stop:next_entry=t+64
        eq=cash+shares*x;peak=max(peak,eq);draw=max(draw,(peak-eq)/peak)
        old_m=m;m=update(m,x*Q,6);s=update(s,abs(x*Q-m),6);slow=update(slow,s,8)
        u=max(1,s//Q)
        before8=ring[(t-8)%64];before4=ring[(t-4)%64]
        # Window t-63..t incl.; eight and four ticks back were read before overwrite.
        ring[t%64]=x
        order=0
        if t>=64:
            if shares and not liquidating:
                if (x+3*u)*opened_quantity<=notional or before8-x>=3*u:
                    liquidating=True;post_stop=True
                elif (x-u-1)*opened_quantity>=notional and x*Q>=m:
                    liquidating=True;post_stop=False
            if liquidating and shares:order=-min(63,shares)
            elif t>=next_entry and (not shares or lots<3):
                # The pre-stop adds and first entry require the same dip confirmation.
                if 2*(m-x*Q)>=3*u*Q and s<2*slow and x>before4:
                    low=np.min(ring)
                    confirmed=(x-low>=u and m>=old_m) if post_stop else (2*(x-low)>=u)
                    add_ok=(not shares) or ((x+u)*opened_quantity<=notional and before8-x<3*u)
                    if confirmed and add_ok:
                        full=(2*(m-x*Q)>=5*u*Q)
                        q=min(63,max(0,cash-5)//x)
                        order=q if full else q//2
        if trace:tape[t]=64+order if order>0 else 128-order if order<0 else 0
    return cash+shares*p[-1],draw,fees,fills,tape
