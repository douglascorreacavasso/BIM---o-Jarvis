import unittest,math
from PIL import Image,ImageDraw
from companion_metrics import Snapshot,snapshot,format_hover,short_count,phase_kind,QUEUE_STAGES
from companion_art import make_art
from test_companion_model import status
class TestInfografico(unittest.TestCase):
 def setUp(self):
    self.s=status(updated=100)
    self.s['mining'].update(directory_progress=[['complete',7500],['pending',2000],['protected_hold',500]],file_status=[['extracted',1250,1000]])
    self.s['motriz'].update(queue_counts={**dict.fromkeys(QUEUE_STAGES,0),'publicado':8,'descoberto':15,'hold':2},queue_total=25,campaign={'status':'completed','remaining':0})
    self.s['resources']={'cpu_pct':5.2}
 def test_observed_only(self):
    m=snapshot(self.s,100);self.assertEqual(m.dirs_observed,10000);self.assertEqual(m.extracted,1250);self.assertEqual(m.cpu_pct,5.2);self.assertAlmostEqual(m.dir_fraction,.75)
    self.assertIn('7.500/10.000',format_hover(m));self.assertIn('8/25',format_hover(m))
 def test_stale_and_future(self):
    for now in [196,94]:self.assertEqual(snapshot(self.s,now),Snapshot('error'))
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
    for x in ('x',[],{'updated':100,'mining':5,'schema':'bim-motriz-supervisor/1'}):self.assertEqual(snapshot(x,100),Snapshot('error'))
 def test_no_fake_denominator(self):
    self.s['mining'].pop('directory_progress');m=snapshot(self.s,100);self.assertIsNone(m.dir_fraction)
 def test_explicit_paused(self):
    self.s['enabled']=False;self.assertEqual(snapshot(self.s,100).state,'paused')
 def test_render_alpha_sizes(self):
    m=snapshot(self.s,100)
    for size in (16,32,48,96,104,144):
     a=make_art(size,m,2);self.assertEqual(a.mode,'RGBA');self.assertEqual(a.size,(size,size));self.assertEqual(a.getpixel((0,0))[3],0);self.assertEqual(a.getpixel((size//2,size//2))[3],255)
 def test_animation_only_when_actual(self):
    m=snapshot(self.s,100)
    self.assertNotEqual(make_art(104,m,0).tobytes(),make_art(104,m,1).tobytes())
    self.s['mining']['phase']='waiting_resources';m=snapshot(self.s,100)
    self.assertFalse(m.animated);self.assertEqual(make_art(104,m,0).tobytes(),make_art(104,m,1).tobytes())
 def test_fresh_held_does_not_hide_other(self):
    self.s['mining']['phase']='held';m=snapshot(self.s,100)
    self.assertEqual(m.state,'error');self.assertEqual(m.mining,'held');self.assertEqual(m.motriz,'completed')
 def test_green_pulse_only_confirmed_job(self):
    self.s['mining']['phase']='completed';m=snapshot(self.s,100)
    self.assertTrue(m.animated);self.assertNotEqual(make_art(104,m,0).tobytes(),make_art(104,m,6).tobytes())
    self.assertEqual(phase_kind(m.rings[0].phase),'completed')
    self.assertEqual(phase_kind(m.rings[1].phase),'waiting_resources')
 def test_stale_never_pulses(self):
    m=snapshot(self.s,196);self.assertFalse(m.animated);self.assertNotIn('completed',[j.phase for j in m.rings])
 def test_independent_error_does_not_erase_running(self):
    self.s['motriz']['phase']='held';m=snapshot(self.s,100)
    self.assertEqual(m.state,'error');self.assertEqual(m.mining,'running');self.assertTrue(m.animated)
 def test_round_not_objective(self):
    m=snapshot(self.s,100);self.assertEqual(m.motriz,'completed');self.assertEqual(m.motriz_goal,'waiting_cycle_review')
    self.assertEqual(m.motriz_backlog,15);self.assertEqual(m.motriz_hold,2);self.assertIn('próxima rodada',format_hover(m))
 def test_backlog_stages_not_just_discovered(self):
    q=self.s['motriz']['queue_counts'];q['descoberto']=0;q['testado']=3;self.s['motriz']['queue_total']=13
    self.assertEqual(snapshot(self.s,100).motriz_goal,'waiting_cycle_review')
 def test_hold_prevents_green(self):
    self.s['motriz']['queue_counts']['descoberto']=0;self.s['motriz']['queue_total']=10
    self.assertEqual(snapshot(self.s,100).motriz_goal,'waiting_cycle_review')
 def test_dependency_prevents_green(self):
    self.s['motriz']['queue_counts'].update(descoberto=0,hold=0,publicado=25)
    self.assertEqual(snapshot(self.s,100).motriz_goal,'waiting_mining')
 def test_complete_requires_explicit_proof(self):
    self.s['mining']['phase']='completed';self.s['motriz']['queue_counts'].update(descoberto=0,hold=0,publicado=25)
    self.assertEqual(snapshot(self.s,100).motriz_goal,'waiting_cycle_evidence')
    self.s['motriz']['objective_completion']={'schema':'bim-motriz-objective-completion/1','scope':'mining-to-publication','verified':True,'status':'completed'}
    self.assertEqual(snapshot(self.s,100).motriz_goal,'waiting_cycle_evidence')
    self.s['motriz']['objective_completion'].update(all_candidates_dispositioned=True,validated_publication=True,receipt_id='synthetic-proof')
    self.assertEqual(snapshot(self.s,100).motriz_goal,'waiting_cycle_evidence')
    self.s['motriz']['queue_counts']['descoberto']=1;self.s['motriz']['queue_total']=26
    self.assertEqual(snapshot(self.s,100).motriz_goal,'waiting_cycle_review')
 def test_missing_queue_is_not_zero(self):
    self.s['motriz'].pop('queue_counts');self.s['mining']['phase']='completed'
    m=snapshot(self.s,100);self.assertIsNone(m.motriz_backlog);self.assertEqual(m.motriz_goal,'waiting_cycle_evidence')
 def test_three_registry_items_only(self):
    m=snapshot(self.s,100);self.assertEqual([j.short for j in m.rings],['E','M','D'])
    self.assertEqual(m.rings[2].mode,'consultive_only');self.assertEqual(m.rings[2].phase,'waiting_validation')
    self.assertIsNone(m.rings[2].fraction)
 def test_unverified_duplicate_data_ignored(self):
    self.s['duplicates']={'phase':'completed','count':9999,'source_verified':True}
    m=snapshot(self.s,100);self.assertEqual(m.duplicates,'waiting_validation');self.assertIsNone(m.rings[2].fraction)
 def test_binary_chroma_alpha_and_circle(self):
    for size in (48,96,104,144,208):
     a=make_art(size,snapshot(self.s,100),0)
     self.assertTrue(set(a.getchannel('A').getdata())<= {0,255})
     margin=max(1,round(size*.032));mask=Image.new('L',(size,size),0)
     ImageDraw.Draw(mask).ellipse((margin,margin,size-margin-1,size-margin-1),fill=255)
     for (r,g,b,alpha),expected in zip(a.getdata(),mask.getdata()):
      self.assertFalse(alpha and not expected)
      self.assertFalse(alpha and (r,g,b)==(255,0,255))
 def test_blend_never_magenta(self):
    art=make_art(104,snapshot(self.s,100),2)
    key=Image.new('RGB',art.size,(255,0,255));key.paste(art,(0,0),art)
    for px,a in zip(key.getdata(),art.getchannel('A').getdata()):
     self.assertEqual(px==(255,0,255),a==0)
    for bg in ((240,243,248),(7,15,29)):
     base=Image.new('RGB',art.size,bg);base.paste(art,(0,0),art)
     self.assertEqual(base.getpixel((0,0)),bg)
 def white_marker(self,im,idx):
    size=im.width;center=(size-1)/2;outer=size*(.5-(.052+idx*.071));width=size*(.032 if idx==0 else .027)
    pts=[]
    for y in range(size):
     for x in range(size):
      r,g,b,a=im.getpixel((x,y));radius=math.hypot(x-center,y-center)
      if a==255 and min(r,g,b)>=245 and outer-width-2<=radius<=outer+1:pts.append((x,y))
    return pts
 def test_marker_white_moves_on_active_e(self):
    m=snapshot(self.s,100);p0=self.white_marker(make_art(104,m,0),0);p3=self.white_marker(make_art(104,m,3),0)
    self.assertGreaterEqual(len(p0),8);self.assertGreaterEqual(len(p3),8)
    def centroid(pts):return (sum(x for x,y in pts)/len(pts),sum(y for x,y in pts)/len(pts))
    x0,y0=centroid(p0);x3,y3=centroid(p3);self.assertGreater(math.hypot(x3-x0,y3-y0),18)
 def test_marker_white_moves_on_active_m(self):
    self.s['mining']['phase']='waiting_resources';self.s['motriz']['phase']='running';m=snapshot(self.s,100)
    p0=self.white_marker(make_art(104,m,0),1);p3=self.white_marker(make_art(104,m,3),1)
    self.assertGreaterEqual(len(p0),8);self.assertGreaterEqual(len(p3),8);self.assertNotEqual(p0,p3)
 def test_no_white_marker_on_wait(self):
    self.s['mining']['phase']='waiting_resources';m=snapshot(self.s,100)
    for idx in range(3):self.assertEqual(self.white_marker(make_art(104,m,0),idx),[])
 def test_short_count(self):
    self.assertEqual(short_count(85000),'85k');self.assertEqual(short_count(None),'—')
if __name__=='__main__':unittest.main(verbosity=2)
