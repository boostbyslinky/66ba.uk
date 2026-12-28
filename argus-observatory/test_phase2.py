import sys,types,datetime as dt,importlib.util,math
from pathlib import Path
root=Path(__file__).parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(root.parent/'vigil'));sys.path.insert(0,str(root));import vigil
# observatory imports installed vigil path; local module already present
import observatory as o
for value,expected in [(-10,0),(-1,.25),(0,.5),(1,.75),(10,1)]:
 assert math.isclose(vigil.scale_fraction(value,'grid'),expected)
for role in ('solar','home','battery','grid'):
 low,high=vigil.ROLES[role][2:4];values=[vigil.scale_fraction(low+(high-low)*i/1000,role) for i in range(1001)];assert all(a<=b for a,b in zip(values,values[1:]));assert values[0]==0 and values[-1]==1
start=dt.datetime(2026,12,27,tzinfo=dt.timezone.utc);a=start.timestamp();end=start+dt.timedelta(hours=1)
events=[]
for t in range(0,3600,60):
 for role,val in [('stamp',a+t),('solar',1000),('home',2000),('grid',1000),('battery',50),('battery_power',0),('rate',.1),('off_peak',1),('standing',.5)]:events.append((a+t,role,val))
d,c=o.integrate(events,start,end)
assert d['covered']==3600 and d['home']==2 and d['import']==1 and d['solar']==1 and d['cost']==.1
assert d['tariff']['cheap']['import_energy']> .9999 and d['tariff']['peak']['seconds']==0
assert d['peak_import']==1 and d['peak_export']==0
# No valid NetZero samples: don't make zero look like observed history.
d,c=o.integrate([],start,end);assert d['covered']==0 and d['peak_import'] is None
# One timestamp cannot bridge an hour-long gap.
d,c=o.integrate([e for e in events if e[0]==a],start,end);assert d['covered']==180
print('PASS: nonlinear scales, symmetry endpoints, monotonicity; integrated energy, cost, tariff periods, peaks, freshness gaps')
