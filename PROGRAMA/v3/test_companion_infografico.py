import unittest,time,json,hashlib,os
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageFont
from companion_metrics import Snapshot,snapshot,format_hover,short_count,phase_kind
from companion_art import make_art
from test_companion_model import status
class TestInfografico(unittest.TestCase):
 def setUp(self):
    self.s=status(updated=100)
    self.s['mining'].update(directory_progress=[['complete',7500],['pending',2000],['protected_hold',500]],file_status=[['extracted',1250,1000]])
    self.s['motriz'].update(queue_counts={'publicado':8,'descoberto':15,'hold':2},queue_total=25)
    self.s['resources']={'cpu_pct':5.2}
 def test_observed_only(self):
    m=snapshot(self.s,100); self.assertEqual(m.dirs_observed,10000);self.assertEqual(m.extracted,1250);self.assertEqual(m.cpu_pct,5.2);self.assertAlmostEqual(m.dir_fraction,7500/10000)
    self.assertIn('7.500/10.000',format_hover(m));self.assertIn('8/25',format_hover(m))
 def test_stale_and_future(self):
    for now in [196,94]:
     self.assertEqual(snapshot(self.s,now),Snapshot('error'))
 def test_invalid_numeric(self):
    self.s['resources']['cpu_pct']=float('nan');self.assertIsNone(snapshot(self.s,100).cpu_pct)
    self.s['updated']=float('nan');self.assertEqual(snapshot(self.s,100),Snapshot('error'))
 def test_unknown_metrics(self):
    self.s['mining']['directory_progress'].append(['unknown',100]);self.assertIsNone(snapshot(self.s,100).dir_fraction)
    self.s['mining']['directory_progress']=[['complete',True]];self.assertIsNone(snapshot(self.s,100).dir_fraction)
 def test_duplicate_and_bad_rows(self):
    self.s['mining']['directory_progress']=[['complete',10],['complete',40],['pending',10]]
    self.assertIsNone(snapshot(self.s,100).dir_fraction)
 def test_bad_status(self):
    for x in ('x',[],{'updated':100,'mining':5,'schema':'bim-motriz-supervisor/1'}):
     self.assertEqual(snapshot(x,100),Snapshot('error'))
 def test_no_fake_denominator(self):
    self.s['mining'].pop('directory_progress');m=snapshot(self.s,100);self.assertIsNone(m.dir_fraction)
 def test_explicit_paused(self):
    self.s['enabled']=False;self.assertEqual(snapshot(self.s,100).state,'paused')
 def test_render_alpha_sizes(self):
    m=snapshot(self.s,100)
    for size in (16,32,48,96,144):
     a=make_art(size,m,2);self.assertEqual(a.mode,'RGBA');self.assertEqual(a.size,(size,size));self.assertEqual(a.getpixel((0,0))[3],0);self.assertEqual(a.getpixel((size//2,size//2))[3],255)
 def test_animation_motion_only_when_observed(self):
    m=snapshot(self.s,100)
    self.assertNotEqual(make_art(96,m,0).tobytes(),make_art(96,m,1).tobytes())
    self.s['mining']['phase']='waiting_resources';self.s['motriz']['phase']='waiting_resources';m=snapshot(self.s,100)
    self.assertEqual(make_art(96,m,0).tobytes(),make_art(96,m,1).tobytes())
 def test_malformatted_phase(self):
    self.s['mining']['phase']='held';m=snapshot(self.s,100)
    self.assertEqual(m.state,'error');self.assertEqual(m.mining,'held');self.assertEqual(m.motriz,'completed')
 def test_green_pulse_independent(self):
    m=snapshot(self.s,100)
    self.assertTrue(m.animated)
    self.assertEqual(phase_kind(m.motriz),'completed');self.assertEqual(phase_kind(m.mining),'processing')
    self.s['mining']['phase']='waiting_resources';m=snapshot(self.s,100)
    self.assertTrue(m.animated);self.assertNotEqual(make_art(96,m,0).tobytes(),make_art(96,m,6).tobytes())
 def test_stale_never_pulses(self):
    m=snapshot(self.s,196);self.assertFalse(m.animated);self.assertEqual(phase_kind(m.motriz),'idle')
 def test_independent_error_does_not_erase_running(self):
    self.s['motriz']['phase']='held';m=snapshot(self.s,100)
    self.assertEqual(m.state,'error');self.assertEqual(m.mining,'running');self.assertTrue(m.animated)
 def test_round_only_no_fake_percent(self):
    m=snapshot(self.s,100);self.assertIn('Rodada MOTRIZ',format_hover(m))
    self.assertEqual(m.published,8);self.assertEqual(m.queue_total,25)
 def test_short_count(self):
    self.assertEqual(short_count(85000),'85k');self.assertEqual(short_count(None),'—')
if __name__=='__main__':unittest.main(verbosity=2)
