#include <algorithm>
#include <fstream>
#include <iostream>
#include <vector>
#include <cstdlib>
using namespace std;
struct Tick {int p,deviation,open,age; bool active;};
struct Config {int threshold,initial,pricing,lock,resume,discount,bounce,sell,margin,stop,trend,cap,trail,timeout,rest,floor,target;};
int main(int argc,char**argv){
    if(argc!=3)return 1;
    ifstream prices(argv[1]),configs(argv[2]); vector<int> ps; int p;
    while(prices>>p)ps.push_back(p);
    if(ps.empty() || !configs)return 2;
    vector<Tick> ticks; int total=0,travel=0,op=ps[0],prior=op,age=5,last=op;bool active=false;
    for(size_t i=0;i<ps.size();++i){
        p=ps[i]; if(i%256==0){prior=op;op=p;}
        travel+=abs(p-last);if(i%256==255){active=travel>=320;travel=0;}
        if(i>=64 && abs(p-last)>=32)age=0;else age=min(5,age+1);
        ticks.push_back({p,p*64-total,prior,age,active});total+=p;if(i>=64)total-=ps[i-64];last=p;
    }
    Config c;while(configs>>c.discount>>c.bounce>>c.sell>>c.margin>>c.stop>>c.trend>>c.cap>>c.trail>>c.timeout>>c.rest>>c.floor>>c.target>>c.threshold>>c.initial>>c.pricing>>c.lock>>c.resume){
        int cash=10000,shares=0,q=0,entry=0,pivot=ps[0],armed=0,prev=pivot,peak=cash,dd=0,n=0,opened=0,closed=-100000;
        bool protected_cash=false; bool selling=false;for(size_t i=0;i<ticks.size();++i){
            auto t=ticks[i];p=t.p;int old=shares;
            if(q>0){int fill=min(q,max(0,(cash-5)/p));if(fill){shares+=fill;cash-=5+fill*p;++n;}}
            if(q<0){int fill=min(-q,shares);if(fill && cash+fill*p>=5){shares-=fill;cash+=fill*p-5;++n;}}
            if(bool(old)!=bool(shares)){pivot=p;armed=0;if(shares){entry=p;opened=i;}else{selling=false;closed=i;}}
            int equity=cash+shares*p;peak=max(equity,peak);dd=max(dd,peak-equity);q=0;
            pivot=shares?max(pivot,p):min(pivot,p);
            if(i>=64){
                bool buy=false,sell=false;
                bool bargain=c.floor && shares && entry<=c.floor;
                if(bargain){sell=selling || p>=entry+c.target;}
                else if(shares && (selling || p<=entry-c.stop))sell=true;
                else if(t.active){
                    armed=0;
                    if(shares)sell=p>=240 || (p>16 && p<=pivot-24);
                    else buy=p<240 && (p<=16 || p>=pivot+24);
                }else if(shares){
                    bool recovered=t.deviation>=c.sell*64 && p>=entry+c.margin;
                    if(c.trail<0)sell=recovered && p<=pivot+c.trail;
                    else if(c.trail>0)sell=(pivot>=entry+c.margin && p<=pivot-c.trail);
                    else sell=recovered;
                    if(c.timeout && int(i)-opened>=c.timeout && p<entry)sell=true;
                }
                else if(c.bounce==0){buy=t.deviation<=-64*c.discount && p>t.open-c.trend;}
                else if(t.deviation>=0)armed=0;
                else if(armed){
                    armed=min(armed,p);
                    if(p>prev && p>=armed+c.bounce){buy=p>t.open-c.trend;armed=0;}
                }else if(t.deviation<=-64*c.discount)armed=p;
                if(!shares && c.floor && p<=c.floor && t.age>=5){q=63;}
                else if(sell){selling=true;q=-min(63,shares);}
                else if(t.age>=5 && ((buy && (t.active || int(i)-closed>=c.rest)) || (shares && shares%63==0 && shares<c.cap && p>=entry && p<=entry+4 && cash>=16*p+5)))q=63;
            }
            if(!shares && c.threshold && cash>=10000+c.threshold)protected_cash=true;
            if(q>0){
                int reserve = protected_cash ? c.lock : c.initial;
                if(c.resume && !shares && cash>c.resume)reserve=c.initial;
                if(reserve){
                    int price_limit=c.pricing==256 ? 256 : min(255,p+c.pricing);
                    q=min(q,max(0,(cash-reserve-5)/price_limit));
                }
            }
            prev=p;
        }
        cout<<cash+shares*prev<<" "<<dd<<" "<<n<<"\n";
    }
}
