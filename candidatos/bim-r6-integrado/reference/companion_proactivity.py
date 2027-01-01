"""Project validated local read-only receipts to the companion; no actions from UI."""
from dataclasses import replace
import sys,json
from pathlib import Path
def duplicate_phase(validated,receipt):
    # Only an already validated current receipt may report the handoff. It is NOT completion.
    if validated and isinstance(receipt,dict) and receipt.get('action')=='handoff_to_dot' and receipt.get('transferred') is True:
        return 'transferred'
    return validated[0] if validated else None

def apply_proactivity(metrics,status,stage):
    if metrics.state=='error':return metrics
    stage=Path(stage)
    path=stage/'proactivity-r1'
    if not path.is_dir():return metrics
    if str(path) not in sys.path:sys.path.insert(0,str(path))
    try:
        from duplicate_proactivity import projection
        dp=stage/'duplicate-diagnosis.json'
        rd=json.loads(dp.read_text(encoding='utf-8-sig')) if dp.is_file() and not dp.is_symlink() and dp.stat().st_size<=65536 else None
        d=projection(rd,status=status)
        if d:
            phase=duplicate_phase(d,rd)
            metrics=replace(metrics,duplicates=phase,duplicate_detail=d[1],duplicate_mode='handoff_to_dot' if phase=='transferred' else 'metadata_only_diagnosis')
        from motriz_proactivity import project_receipt
        p=stage/'motriz-proactivity.json'
        if p.is_symlink() or p.stat().st_size>65536:return metrics
        m=project_receipt(json.loads(p.read_text(encoding='utf-8-sig')),status)
        if m:metrics=replace(metrics,motriz_goal=m['state'],motriz_detail=m['detail']+' '+m['next_step'])
    except (OSError,ValueError,ImportError,TypeError,KeyError):pass
    try:
        vroot=stage/'megavisi-r1';p=stage/'megavisi-development.json'
        if vroot.is_dir() and (vroot/'phase1-request.json').is_file():
            if str(vroot) not in sys.path:sys.path.insert(0,str(vroot))
            from megavisi_task import projection
            if p.is_file() and not p.is_symlink() and p.stat().st_size<=65536:
                v=projection(json.loads(p.read_text(encoding='utf-8-sig')),status)
            else:v=None
            if v:metrics=replace(metrics,megavisi_phase=v[0],megavisi_detail=v[1])
            else:metrics=replace(metrics,megavisi_phase='waiting_evidence',megavisi_detail='MegaVisi: aguardando recibo atualizado da fase 1.')
    except (OSError,ValueError,TypeError,ImportError,KeyError):pass
    return metrics

