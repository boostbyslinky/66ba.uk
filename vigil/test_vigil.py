import unittest
import datetime as dt
import json
from pathlib import Path
from unittest.mock import patch
import vigil as d

def state(value,unit,reported=None):
    v={"state":str(value),"attributes":{"unit_of_measurement":unit}}
    if reported: v["last_reported"]=reported
    return v
class TestMapping(unittest.TestCase):
    def test_solar(self):
        self.assertEqual(d.scale(d.reading(state(1500,"W"),"solar"),"solar"),(50,False))
    def test_solar_expanded_range(self):
        for kw,position in [(0,0),(.25,8),(.5,17),(1,33),(1.5,50),(2,57),(3,71),(4,86),(5,100)]:
            with self.subTest(kw=kw):
                self.assertEqual(d.scale(kw,"solar"),(position,False))
        self.assertEqual(d.scale(7,"solar"),(100,True))
    def test_solar_monotonic_and_artwork_ticks(self):
        positions=[d.scale_fraction(n/100,"solar") for n in range(501)]
        self.assertTrue(all(a<b for a,b in zip(positions,positions[1:])))
        for kw,expected in [(0,0),(.5,1/6),(1,1/3),(1.5,.5),(2,4/7),(3,5/7),(4,6/7),(5,1)]:
            self.assertIn(kw,d.SOLAR_MAJOR_TICKS)
            self.assertAlmostEqual(d.scale_fraction(kw,"solar"),expected)
    def test_home(self):
        self.assertEqual(d.scale(d.reading(state(5,"kW"),"home"),"home"),(69,False))
    def test_home_expanded_low_range(self):
        for kw,position in [(0,0),(.5,12),(1,25),(1.5,38),(2,50),(4,62),(6,75),(8,88),(10,100),(.725,18)]:
            with self.subTest(kw=kw):
                self.assertEqual(d.scale(kw,"home"),(position,False))
        self.assertEqual(d.scale(12,"home"),(100,True))
        self.assertEqual(d.scale(-.5,"home"),(0,True))
    def test_home_tick_positions(self):
        self.assertEqual([d.scale_fraction(v,"home") for v in d.HOME_MAJOR_TICKS],
                         [n/8 for n in range(9)])
        self.assertEqual([d.scale_fraction(v,"home") for v in d.HOME_MINOR_TICKS],
                         [(2*n+1)/16 for n in range(8)])
    def test_home_monotonic(self):
        positions=[d.scale_fraction(n/100,"home") for n in range(1001)]
        self.assertTrue(all(a<b for a,b in zip(positions,positions[1:])))
    def test_battery(self):
        self.assertEqual(d.scale(d.reading(state(80,"%"),"battery"),"battery"),(80,False))
    def test_grid_center_and_polarity(self):
        self.assertEqual(d.scale(0,"grid"),(50,False))
        self.assertEqual(d.scale(d.reading(state(8000,"W"),"grid",-1),"grid"),(6,False))
        self.assertEqual(d.scale(d.reading(state(8000,"W"),"grid",1),"grid"),(94,False))
    def test_grid_nonlinear_endpoints(self):
        for kw,position in [(-10,0),(-1,25),(-.5,38),(0,50),(.5,62),(1,75),(10,100)]:
            self.assertEqual(d.scale(kw,"grid"),(position,False))
        values=[d.scale_fraction(x/100,"grid") for x in range(-1000,1001)]
        self.assertTrue(all(a<b for a,b in zip(values,values[1:])))
        for x in range(1001):
            self.assertAlmostEqual(d.scale_fraction(x/100,"grid")+d.scale_fraction(-x/100,"grid"),1)
    def test_overrange(self):
        self.assertEqual(d.scale(7,"solar"),(100,True))
        self.assertEqual(d.scale(-12,"grid"),(0,True))
    def test_invalid_sensor_values(self):
        for val,unit,role in [("unavailable","W","home"),("nan","W","home"),(12,"kWh","home"),(-2,"kW","solar"),(101,"%","battery")]:
            with self.subTest(val=val),self.assertRaises(d.Fault):
                d.reading(state(val,unit),role)
    def test_stale(self):
        now=dt.datetime(2026,12,23,12,0,tzinfo=dt.timezone.utc)
        with self.assertRaises(d.Fault):
            d.reading(state(3,"kW","2026-12-23T11:50:00Z"),"home",now=now)
        self.assertEqual(d.reading(state(3,"kW","2026-12-23T11:59:00Z"),"home",now=now),3)
    def test_http_opt_in(self):
        with self.assertRaises(d.Fault): d.validate_ha_url("http://192.168.20.41:8123")
        self.assertEqual(d.validate_ha_url("https://ha.example"),"https://ha.example")
    def test_vu_contract(self):
        vu=d.VU("example-test-key")
        with patch("vigil.request_json",return_value={"status":"ok","data":None}) as req:
            vu.value("AABB",50)
            self.assertIn("/dial/AABB/set?",req.call_args.args[0])
            self.assertIn("value=50",req.call_args.args[0])
            vu.face("AABB",d.FACES/"solar.png")
            self.assertIn("/image/set?",req.call_args.args[0])
            self.assertIn(b'name="imgfile"',req.call_args.kwargs["data"])
    def test_vu_rejection(self):
        with patch("vigil.request_json",return_value={"status":"fail"}):
            with self.assertRaises(d.Fault): d.VU("test").value("AB",20)
    def test_faces(self):
        import struct
        for p in d.FACES.glob("*.png"):
            self.assertEqual(struct.unpack(">II",p.read_bytes()[16:24]),(200,144))
    def test_ha_get_only(self):
        with patch("vigil.request_json",return_value={}) as req:
            ha=d.HA({"ha_url":"https://ha.local","ha_token":"test"})
            ha.state("sensor.power")
            self.assertEqual(req.call_args.args[0],"https://ha.local/api/states/sensor.power")
            self.assertNotIn("data",req.call_args.kwargs)
class TestGatewayFreshness(unittest.TestCase):
    def setUp(self):
        self.cfg = {"dials": {r: {"entity": d.POWERWALL_PREFIX+s, "sign": 1}
                             for r,s in d.POWERWALL_ENTITIES.items()}}
        now=dt.datetime.now(dt.timezone.utc)
        self.old=(now-dt.timedelta(minutes=11)).isoformat()
        self.fresh=(now-dt.timedelta(seconds=30)).isoformat()
        self.future=(now+dt.timedelta(minutes=3)).isoformat()
        self.states = {r:state(v,u,t) for r,v,u,t in [
            ("solar",0,"kW",self.old), ("home",3.378,"kW",self.fresh),
            ("battery",46.794,"%",self.fresh), ("grid",-.004,"kW",self.fresh)]}
        self.ha=type("HAStub",(),{"state": lambda _, entity: self.states[
             next(r for r, m in self.cfg["dials"].items() if m["entity"]==entity)]})()
    def test_nighttime_solar(self):
        self.assertEqual(d.snapshot(self.ha,self.cfg)["solar"],(0,True))
    def test_all_stale(self):
        for s in self.states.values(): s["last_reported"]=self.old
        self.assertTrue(all(isinstance(v,d.Fault) for v in d.snapshot(self.ha,self.cfg).values()))
    def test_unavailable(self):
        self.states["solar"]["state"]="unavailable"
        self.assertIsInstance(d.snapshot(self.ha,self.cfg)["solar"],d.Fault)
    def test_future(self):
        self.states["solar"]["last_reported"]=self.future
        self.assertIsInstance(d.snapshot(self.ha,self.cfg)["solar"],d.Fault)
    def test_unrelated_sensor(self):
        self.cfg["dials"]["home"]["entity"]="sensor.other_power"
        self.assertIsInstance(d.snapshot(self.ha,self.cfg)["solar"],d.Fault)
    def test_invalid_peers(self):
        for r in ("home","grid","battery"): self.states[r]["state"]="unavailable"
        self.assertIsInstance(d.snapshot(self.ha,self.cfg)["solar"],d.Fault)
    def test_missing_timestamp(self):
        del self.states["solar"]["last_reported"]
        self.assertIsInstance(d.snapshot(self.ha,self.cfg)["solar"],d.Fault)
class TestBench(unittest.TestCase):
    def setUp(self):
        self.cfg={"vu_key":"test","dials":{r:{"uid":f"A{n}"} for n,r in enumerate(d.ROLES)}}
    def test_active_service_rejected(self):
        with patch("vigil.subprocess.run") as proc, patch("vigil.VU") as vu:
            proc.return_value.returncode=0
            with self.assertRaises(d.Fault):
                d.bench(self.cfg)
            vu.assert_not_called()
    def test_marked_bench_steps_and_restores(self):
        with patch("vigil.subprocess.run") as proc, patch("vigil.VU") as vu, patch("vigil.run", return_value=True) as restore, patch("vigil.time.sleep"), patch("builtins.input"):
            proc.return_value.returncode=3
            vu.return_value.list.return_value=list(self.cfg["dials"].values())
            self.assertTrue(d.bench(self.cfg))
            self.assertEqual([c.args[1] for c in vu.return_value.value.call_args_list],[0]*4+[50]*4+[100]*4)
            self.assertEqual([c.args[1].name for c in vu.return_value.face.call_args_list],["bench-0.png"]*4+["bench-50.png"]*4+["bench-100.png"]*4)
            restore.assert_called_once_with(self.cfg,once=True)
    def test_bench_interruption_restores(self):
        with patch("vigil.subprocess.run") as proc, patch("vigil.VU") as vu, patch("vigil.run", return_value=True) as restore, patch("vigil.time.sleep"), patch("builtins.input",side_effect=KeyboardInterrupt):
            proc.return_value.returncode=3
            vu.return_value.list.return_value=list(self.cfg["dials"].values())
            with self.assertRaises(KeyboardInterrupt):
                d.bench(self.cfg)
            restore.assert_called_once_with(self.cfg,once=True)
class TestSourceSelection(unittest.TestCase):
    def setUp(self):
        self.now=dt.datetime.now(dt.timezone.utc)
        self.cfg={"dials":{r:{"entity":d.POWERWALL_PREFIX+suffix,"sign":1}
                            for r,suffix in d.POWERWALL_ENTITIES.items()}}
        self.items={}
        for role, value, unit in [("solar",0,"kW"),("home",.71,"kW"),("battery",44.54,"%"),("grid",0,"kW")]:
            eid=self.cfg["dials"][role]["entity"]
            self.items[eid]={"entity_id":eid,**state(value,unit,self.now.isoformat())}
        for role,value,unit in [("solar",0,"W"),("home",849,"W"),("battery",39.615,"%"),("grid",0,"W")]:
            eid=d.NETZERO_ENTITIES[role]
            self.items[eid]={"entity_id":eid,**state(value,unit,self.now.isoformat())}
        self.items[d.NETZERO_TIMESTAMP]={"entity_id":d.NETZERO_TIMESTAMP,"state":self.now.isoformat()}
        self.ha=type("HAStub",(),{"states":lambda _:list(self.items.values())})()
    def local_down(self):
        for role,c in self.cfg["dials"].items(): self.items[c["entity"]]["state"]="unavailable"
    def test_prefer_netzero(self):
        source, values, _=d.source_snapshot(self.ha,self.cfg)
        self.assertEqual(source,"netzero")
        self.assertEqual(values["home"][0],.849)
    def test_full_fallback(self):
        self.local_down()
        source,values,_=d.source_snapshot(self.ha,self.cfg)
        self.assertEqual(source,"netzero")
        self.assertEqual(values["home"][0],.849)
        self.assertEqual(values["battery"][0],39.615)
        self.assertEqual(d.scale(values["home"][0],"home"),(21,False))
    def test_no_mixed_sources(self):
        self.items[self.cfg["dials"]["solar"]["entity"]]["state"]="unavailable"
        source,values,_=d.source_snapshot(self.ha,self.cfg)
        self.assertEqual(source,"netzero")
        self.assertEqual(values["home"][0],.849)
    def test_recover_netzero(self):
        original=self.items[d.NETZERO_TIMESTAMP]["state"]
        self.items[d.NETZERO_TIMESTAMP]["state"]=(self.now-dt.timedelta(seconds=181)).isoformat()
        source,values,_=d.source_snapshot(self.ha,self.cfg)
        self.assertEqual(source,"local")
        self.assertEqual(values["home"][0],.71)
        self.items[d.NETZERO_TIMESTAMP]["state"]=original
        self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"netzero")
    def test_local_fallback_whole_group(self):
        self.items[d.NETZERO_ENTITIES["grid"]]["state"]="unavailable"
        source,values,_=d.source_snapshot(self.ha,self.cfg)
        self.assertEqual(source,"local")
        self.assertEqual(values["home"][0],.71)
        self.assertEqual(values["battery"][0],44.54)
    def test_missing_cloud_timestamp_local_fallback(self):
        del self.items[d.NETZERO_TIMESTAMP]
        self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"local")
    def test_future_cloud_timestamp_local_fallback(self):
        self.items[d.NETZERO_TIMESTAMP]["state"]=(self.now+dt.timedelta(seconds=60)).isoformat()
        self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"local")
    def test_stale_cloud_even_when_ha_recent(self):
        self.local_down()
        self.items[d.NETZERO_TIMESTAMP]["state"]=(self.now-dt.timedelta(seconds=181)).isoformat()
        source,values,_=d.source_snapshot(self.ha,self.cfg)
        self.assertEqual(source,"fault")
        self.assertTrue(all(isinstance(x,d.Fault) for x in values.values()))
    def test_future_cloud_timestamp(self):
        self.local_down()
        self.items[d.NETZERO_TIMESTAMP]["state"]=(self.now+dt.timedelta(seconds=60)).isoformat()
        self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"fault")
    def test_missing_timestamp(self):
        self.local_down()
        del self.items[d.NETZERO_TIMESTAMP]
        self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"fault")
    def test_invalid_cloud_value(self):
        self.local_down()
        self.items[d.NETZERO_ENTITIES["grid"]]["state"]="unavailable"
        self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"fault")
    def test_cloud_steady_solar_valid(self):
        self.local_down()
        self.items[d.NETZERO_ENTITIES["solar"]]["last_reported"]=(self.now-dt.timedelta(hours=12)).isoformat()
        source,values,_=d.source_snapshot(self.ha,self.cfg)
        self.assertEqual(source,"netzero")
        self.assertEqual(values["solar"][0],0)
    def test_cloud_import_export_sign(self):
        self.local_down()
        for val in (-850,850):
            self.items[d.NETZERO_ENTITIES["grid"]]["state"]=str(val)
            self.assertEqual(d.source_snapshot(self.ha,self.cfg)[1]["grid"][0],val/1000)
    def test_no_unverified_site_fallback(self):
        self.local_down()
        self.cfg["dials"]["home"]["entity"]="sensor.unrelated_home"
        self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"fault")
    def test_ha_connection_failure(self):
        with patch.object(self.ha,"states",side_effect=d.Fault("connection")):
            self.assertEqual(d.source_snapshot(self.ha,self.cfg)[0],"fault")
if __name__=="__main__": unittest.main()
