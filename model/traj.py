import json,math,sys
w=json.load(open(sys.argv[1]))
LAT=[round(-5.6-0.2*i,1) for i in range(9)];LON=[round(105.6+0.2*j,1) for j in range(13)]
NT=48
def uv(level):
    U=[[[0]*13 for _ in range(9)] for _ in range(NT)];V=[[[0]*13 for _ in range(9)] for _ in range(NT)]
    for k,p in enumerate(w):
        i,j=divmod(k,13)
        for t in range(NT):
            s=p['hourly'][f'wind_speed_{level}'][t];d=math.radians(p['hourly'][f'wind_direction_{level}'][t])
            U[t][i][j]=-s*math.sin(d);V[t][i][j]=-s*math.cos(d)
    return U,V
def interp(F,t,lat,lon):
    t=min(max(t,0),NT-1.0001);t0=int(t);ft=t-t0
    fi=(-5.6-lat)/0.2;fj=(lon-105.6)/0.2
    fi=min(max(fi,0),7.9999);fj=min(max(fj,0),11.9999);i0,j0=int(fi),int(fj);di,dj=fi-i0,fj-j0
    def sp(tt):
        G=F[tt];return (G[i0][j0]*(1-di)*(1-dj)+G[i0+1][j0]*di*(1-dj)+G[i0][j0+1]*(1-di)*dj+G[i0+1][j0+1]*di*dj)
    return sp(t0)*(1-ft)+sp(min(t0+1,NT-1))*ft
def run(U,V,lat,lon,t,hours,sign):
    dt=300;pts=[(t,lat,lon)];n=int(hours*3600/dt)
    for k in range(n):
        u=interp(U,t,lat,lon);v=interp(V,t,lat,lon)
        lat+=sign*v*dt/111000;lon+=sign*u*dt/(111000*math.cos(math.radians(lat)));t+=sign*dt/3600
        if (k+1)%2==0: pts.append((round(t,3),lat,lon))
        if t<0 or t>NT-1: break
    return pts
def km(a,b,c,d): return math.hypot((a-c)*111,(b-d)*111*math.cos(math.radians(a)))
JK=(-6.18,106.83)
SRC={'Suralaya':(-5.89,106.03),'Lontar':(-6.06,106.46),'Cikarang':(-6.30,107.15),'Karawang':(-6.32,107.33)}
for c,(a,b) in SRC.items(): print(c,'distance to Jakarta km',round(km(a,b,*JK)))
out={}
for level in ['10m','100m']:
    U,V=uv(level);print('\n=== level',level)
    back={}
    for h in range(24):
        p=run(U,V,JK[0],JK[1],24+h,24,-1);back[h]=[[round(x[1],3),round(x[2],3)] for x in p[::6]]
        near=[]
        for c,(a,b) in SRC.items():
            d,tt=min((km(x[1],x[2],a,b),24+h-x[0]) for x in p)
            if d<20: near.append(f'{c} {round(d)}km {tt:.1f}h before')
        print(f'arrive {h:02d}:00 ->',near or 'no source within 20 km in 24h')
    fwd={}
    for c,(a,b) in SRC.items():
        hits=[]
        for t in range(12,24+21):
            p=run(U,V,a,b,t,24,1)
            d,tt=min((km(x[1],x[2],*JK),x[0]) for x in p)
            if d<15: hits.append((t,round(tt-t,1),round(d)))
        print('FWD',c,[(f"{'14' if t<24 else '15'}Aug {t%24:02d}:00",f'{dur}h',f'{d}km') for t,dur,d in hits])
    out[level]=back
json.dump(out,open('back.json','w'),separators=(',',':'))
