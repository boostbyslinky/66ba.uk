import sys,json,time
sys.dont_write_bytecode=True
sys.path.insert(0,'/opt/vigil')
import vigil
cfg=vigil.load(vigil.CONFIG);vu=vigil.VU(cfg['vu_key']);source,readings,detail=vigil.source_snapshot(vigil.HA(cfg),cfg)
out={'source':source,'dials':{}}
for role,d in cfg['dials'].items():
    status=vu.dial(d['uid'],'status')
    r=readings[role]
    out['dials'][role]={'telemetry':None if isinstance(r,vigil.Fault) else r[0],'expected_percent':None if isinstance(r,vigil.Fault) else vigil.scale(r[0],role)[0],**{k:status.get(k) for k in ('value','value_changed','value_failures','value_unresponsive','backlight_changed','backlight_unresponsive','image_changed')}}
print(json.dumps(out))
