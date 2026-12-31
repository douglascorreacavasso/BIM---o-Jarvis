"""Fixed BIM tray -> native CCS chat launcher. No arbitrary subprocess routes."""
import hashlib,os,subprocess,sys
from pathlib import Path
PINS = {'bim_ccs_chat_host.py': '3f3cc4ab65fb69b8a818f7ce5d3faa2ccd78919ed546ebe4f0184160d56a24a6', 'bim_ccs_chat_native.py': '76ba9765deb4df4b143b95d10adba74122a80907cbfc3a860cd5cd7ef2c9be31', 'bim_ccs_feed.py': 'df9365fb46b6da1300623abe8d5ad9d2a9566fb7201aace6e0b2c74b9de7d0f1', 'bim_ccs_conversation.py': '78d7e350992e7ebf0ac45bb387083bb451d3e44d48b8dbd29813bcbd3297bda7', 'ccs_bim_route.cjs': 'a3161c931cf17515a1bde741ceaeed9dd6924d2ab22a88324b91401647f7ea73', 'ollama_guard.py': 'dcfe875287108e0afacddf3b233dbe4a3cd4736b41f5273b32e8579c785a6f14'}
def command(stage,local=None,python=None):
    local=Path(local or os.environ["LOCALAPPDATA"]).resolve()
    stage=Path(stage).resolve(strict=True)
    if stage!=(local/"BIM"/"supervisao-motriz-v1").resolve():raise PermissionError("Wrong BIM scope")
    package=local/"Programs"/"BIM"/"PROGRAMA"/"ccs-chat-r2"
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
