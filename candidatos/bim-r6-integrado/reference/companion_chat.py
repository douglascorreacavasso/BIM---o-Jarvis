"""Fixed BIM tray -> native CCS chat launcher. No arbitrary subprocess routes."""
import hashlib,os,subprocess,sys
from pathlib import Path
PINS = {'bim_ccs_chat_host.py': '8ffe2015ffd19002e0e080d1d13e770da004f6bd0a4dff9810d53091da9983ed', 'bim_ccs_chat_native.py': '7c9987e5ed924646836f8925189f99a614518223650d464daaacb89219cf62e9', 'bim_ccs_conversation.py': '78d7e350992e7ebf0ac45bb387083bb451d3e44d48b8dbd29813bcbd3297bda7', 'bim_ccs_feed.py': '07bfb3a985f9e044a34c5409281698c00edf4cf6f78d4627800bf7320131034d', 'bim_project_manager.py': 'aa4a717c10fe5b09cf0bf6fce379ffcbdd6e73acbf7ab697931a6c548fd8a240', 'ccs_bim_route.cjs': 'a3161c931cf17515a1bde741ceaeed9dd6924d2ab22a88324b91401647f7ea73', 'ollama_guard.py': 'dcfe875287108e0afacddf3b233dbe4a3cd4736b41f5273b32e8579c785a6f14', 'project_manager_watch.py': 'ce7cc7707a55e5abafd79847c0473ceb41d3b015d1151afd58efb714f751ef88', 'bim_fixture_policy.py': '8a8499451e6b755ac1fe87153393d3eab7e418d64b3b949b5777f8d0ea77f0ca', 'bim_independent_fixture_runner.py': '0684d830ecdd0a77da37fb7652ef05d95e0cf9f6e0eee895a13fe7398bbcece6', 'bim_objective_plan.py': '1deed06ecba75b44974742c59301bb383efdea697ceed994df68f8fb02683c7c', 'bim_rip_source_evidence.py': '02e322e9c64b994ec6278a54d2ddbf78aa1f2e14d0c75063497370588f7c2dda', 'INDEPENDENT-FIXTURE-CONTRACT.json': '6597679f948d5ecd25ea31439b4d539ecd2e89ca06960b568723c2e411b6b851', 'motriz_receipt_observer.py': '9316de87e4e007e33b58a9672e18dee2390bd883e3ffea51a63bbcce09268105'}
def command(stage,local=None,python=None):
    local=Path(local or os.environ["LOCALAPPDATA"]).resolve()
    stage=Path(stage).resolve(strict=True)
    if stage!=(local/"BIM"/"supervisao-motriz-v1").resolve():raise PermissionError("Wrong BIM scope")
    package=local/"Programs"/"BIM"/"PROGRAMA"/"ccs-chat-r4"
    for name,sha in PINS.items():
        path=package/name
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise PermissionError("Chat source not verified")
    executable=Path(python or sys.executable)
    if not executable.is_file():raise FileNotFoundError("BIM python missing")
    history=local/"BIM"/"ccs-chat-r2"/"history.json"
    return [str(executable),"-B",str(package/"bim_ccs_chat_native.py"),"--stage",str(stage),
            "--history",str(history),"--loaded-model"]
def open_chat(stage):
    return subprocess.Popen(command(stage),creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),
                            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
