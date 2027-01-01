"""Fixed BIM tray -> native CCS chat launcher. No arbitrary subprocess routes."""
import hashlib,os,subprocess,sys
from pathlib import Path
PINS = {'bim_ccs_chat_host.py': 'ee9b285aa790e9a97bf03f7f2f0dee3f48b6e127878b2118f512e2b2c878730f', 'bim_ccs_chat_native.py': '3b7a551e9fd7d95426fcd91354e4ef51beeb87ca0570b3381b5b1b9d337b75fb', 'bim_ccs_conversation.py': '78d7e350992e7ebf0ac45bb387083bb451d3e44d48b8dbd29813bcbd3297bda7', 'bim_ccs_feed.py': '07bfb3a985f9e044a34c5409281698c00edf4cf6f78d4627800bf7320131034d', 'bim_project_manager.py': 'd623997847fa9ed7bcc2243b06ae46c4088e78a6e6f706153ca6f935b42db145', 'ccs_bim_route.cjs': 'a3161c931cf17515a1bde741ceaeed9dd6924d2ab22a88324b91401647f7ea73', 'ollama_guard.py': 'dcfe875287108e0afacddf3b233dbe4a3cd4736b41f5273b32e8579c785a6f14', 'project_manager_watch.py': '5c27cb54e2d3ea7a70d85d97c5442d4b475fd31a756493ecae99211432a1ab57', 'bim_fixture_policy.py': '8a8499451e6b755ac1fe87153393d3eab7e418d64b3b949b5777f8d0ea77f0ca', 'bim_independent_fixture_runner.py': '0684d830ecdd0a77da37fb7652ef05d95e0cf9f6e0eee895a13fe7398bbcece6', 'bim_objective_plan.py': '1deed06ecba75b44974742c59301bb383efdea697ceed994df68f8fb02683c7c', 'bim_rip_source_evidence.py': '02e322e9c64b994ec6278a54d2ddbf78aa1f2e14d0c75063497370588f7c2dda', 'INDEPENDENT-FIXTURE-CONTRACT.json': '6597679f948d5ecd25ea31439b4d539ecd2e89ca06960b568723c2e411b6b851', 'motriz_receipt_observer.py': '9316de87e4e007e33b58a9672e18dee2390bd883e3ffea51a63bbcce09268105', 'bim_ccs_threads.py': 'bd01129c3b70c9fddb6799f177b351f49bc8df867af4e34c75e47eacabce5507', 'bim_ccs_three_pane.py': 'c6ac7780c3e3dd666cf9a223e9c0590471f4c537b18b18e009fb65a1ae58abea', 'bim_ccs_workspace.py': '2f3b21d574271ab39d9b180b9d8655446f26d9e07f701e4776b2cd5c8ef59c8d', 'bim_native_project_catalog.py': '3b215874112009ac79e52a9b530743e7115140e9290de1b3ba63ac8745674679', 'bim_priority_policy.py': 'e2548472ab52828ed4459e27b7630adcfe93dc9d63cb04c276c8648e23130033', 'bim_new_project_intake.py': '068cca08483f1fc4cb991bb861cdef736a0b800b7fa2507572f6a30c2ede6e0d', 'bim_rip_clean_plan.py': '12441bc1cc3fe23098435974c9d377792609584bde61ae91a0b4a9327a33aa53', 'bim_rip_clean_observer.cjs': '95f2c2cff7fb19e0f5de7ef6d9e6269d782365705934345b26bfa48936eb26e8'}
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
