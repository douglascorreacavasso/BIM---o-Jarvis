"""Run exact panel in minimal DOM fixture against actual HTTP App."""
import pathlib,tempfile,subprocess,json
from test_http_integration import FixtureMemory,t,create
from triage_r163 import Triage
if __name__=="__main__":
 with tempfile.TemporaryDirectory(prefix="bim-r163-dom-") as tmp:
  d=pathlib.Path(tmp);m=FixtureMemory(d/"evidence.sqlite")
  tasks=[t("a-long",60,60),t("b-short",60,30,title="<img src=x onerror=alert(1)>"),t("c-short",60,30)]
  for x in tasks:m.evidence(x)
  p=d/"tasks.json";p.write_text(json.dumps(tasks))
  app=create(d/"stage");app.r163=Triage(m)
  try:subprocess.run(["node","test_panel_contract.cjs",app.web(),str(p)],check=True)
  finally:app.close()

