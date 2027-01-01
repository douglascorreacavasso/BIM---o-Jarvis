"""Fixed BIM tray -> native CCS chat launcher. No arbitrary subprocess routes."""
import hashlib,os,subprocess,sys
from pathlib import Path
PINS = {'bim_ccs_chat_host.py': 'f6377e49874ccf581044e7f797b5605fec01aecb7b679ff8260ea065f27e2f37', 'bim_ccs_chat_native.py': '3b7a551e9fd7d95426fcd91354e4ef51beeb87ca0570b3381b5b1b9d337b75fb', 'bim_ccs_conversation.py': '78d7e350992e7ebf0ac45bb387083bb451d3e44d48b8dbd29813bcbd3297bda7', 'bim_ccs_feed.py': '07bfb3a985f9e044a34c5409281698c00edf4cf6f78d4627800bf7320131034d', 'bim_project_manager.py': 'aa4a717c10fe5b09cf0bf6fce379ffcbdd6e73acbf7ab697931a6c548fd8a240', 'ccs_bim_route.cjs': 'a3161c931cf17515a1bde741ceaeed9dd6924d2ab22a88324b91401647f7ea73', 'ollama_guard.py': 'dcfe875287108e0afacddf3b233dbe4a3cd4736b41f5273b32e8579c785a6f14', 'project_manager_watch.py': 'ce7cc7707a55e5abafd79847c0473ceb41d3b015d1151afd58efb714f751ef88', 'bim_fixture_policy.py': '8a8499451e6b755ac1fe87153393d3eab7e418d64b3b949b5777f8d0ea77f0ca', 'bim_independent_fixture_runner.py': '0684d830ecdd0a77da37fb7652ef05d95e0cf9f6e0eee895a13fe7398bbcece6', 'bim_objective_plan.py': '1deed06ecba75b44974742c59301bb383efdea697ceed994df68f8fb02683c7c', 'bim_rip_source_evidence.py': '02e322e9c64b994ec6278a54d2ddbf78aa1f2e14d0c75063497370588f7c2dda', 'INDEPENDENT-FIXTURE-CONTRACT.json': '6597679f948d5ecd25ea31439b4d539ecd2e89ca06960b568723c2e411b6b851', 'motriz_receipt_observer.py': '9316de87e4e007e33b58a9672e18dee2390bd883e3ffea51a63bbcce09268105', 'bim_ccs_threads.py': 'bd01129c3b70c9fddb6799f177b351f49bc8df867af4e34c75e47eacabce5507', 'bim_ccs_three_pane.py': '6e5463cf76d41ae874a6b23b1dbf070568d2b2a7c86701268c1b5b12fa097724', 'bim_ccs_workspace.py': 'bb27cc46630147c363fe917c5e5806607be4f8af5e48818f67a0a641d5898e59', 'bim_native_project_catalog.py': 'aea564f5658913e2a115ce01ae24c4bfe8e78d7b9a6dde1f29121cbcdf5b9f39', 'bim_new_project_intake.py': '068cca08483f1fc4cb991bb861cdef736a0b800b7fa2507572f6a30c2ede6e0d'}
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
