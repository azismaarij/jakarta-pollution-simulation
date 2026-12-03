import sys,io,json,numpy as np,netCDF4
from remotezip import RemoteZip
B='https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EDGAR/datasets/v81_FT2022_AP_new/monthly'
YEAR=2022
BOX=(-7.4,-5.4,105.5,108.2)   # lat min,max, lon min,max
import os
out=json.load(open('edgar_box_2022.json')) if os.path.exists('edgar_box_2022.json') else {}
for pol in ('SO2','NOx'):
  for sec in ('POWER_INDUSTRY','IND_COMBUSTION','IND_PROCESSES'):
    if f'{pol}_{sec}' in out: continue
    url=f'{B}/{pol}/bkl_{sec}/bkl_{sec}_emi_nc.zip'
    with RemoteZip(url) as z:
      name=[n for n in z.namelist() if f'_{YEAR}_bkl' in n][0]
      info=z.getinfo(name)
      data=z.read(name)            # only this member is fetched (range request)
    d=netCDF4.Dataset('x',memory=data)
    lat=d.variables['lat'][:];lon=d.variables['lon'][:]
    v=[k for k in d.variables if k not in('lat','lon','time')][0]
    i=np.where((lat>=BOX[0])&(lat<=BOX[1]))[0];j=np.where((lon>=BOX[2])&(lon<=BOX[3]))[0]
    arr=np.array(d.variables[v][:,i.min():i.max()+1,j.min():j.max()+1]).sum(axis=0)   # Mg/yr
    out[f'{pol}_{sec}']={'lat':[float(x) for x in lat[i]],'lon':[float(x) for x in lon[j]],'t':np.round(arr,1).tolist()}
    print(pol,sec,name,'compressed MB',round(info.compress_size/1e6,1),'box total t/yr',round(float(arr.sum())),flush=True)
    del data,d
    json.dump(out,open('edgar_box_2022.json','w'))
json.dump(out,open('edgar_box_2022.json','w'))
