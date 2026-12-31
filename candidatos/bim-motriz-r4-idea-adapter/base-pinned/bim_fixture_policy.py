"""Deterministic grant/checkpoint decisions for pinned synthetic fixtures."""
import hashlib,json
def key(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def grant_for(job_id,association,contract,receipt_id):
    if association.get('association_verified') is not True or not isinstance(contract,dict):return None
    return {'schema':'bim.synthetic-fixture-grant/1','job_id':job_id,'grant_id':receipt_id,
            'clean_id':association['clean_id'],'source_manifest':association['manifest_sha256'],
            'source_receipt_id':association['source_receipt_id'],'runner_sha256':contract['runner_sha256'],
            'scope':'synthetic_only','legacyApproval':False,'personal_data_allowed':False,
            'origin':'explicit_local_user_request'}
def decide_fixture(job_id,association,contract,events,checkpoint=None):
    if association.get('association_verified') is not True or not isinstance(contract,dict):
        return {'state':'contract_unverified','dispatch':False}
    grants=[]
    for e in events:
        if not isinstance(e,dict) or e.get('job_id')!=job_id:continue
        g=e.get('fixture_grant')
        expected=grant_for(job_id,association,contract,e.get('receipt_id'))
        if isinstance(g,dict) and g==expected and isinstance(g.get('grant_id'),str) and g['grant_id']:grants.append(g)
    if not grants:return {'state':'awaiting_authorization','dispatch':False}
    g=grants[-1]; k=key(g)
    # A native execution attempt for this exact grant is not repeated automatically.
    for e in events:
        if isinstance(e,dict) and e.get('job_id')==job_id and e.get('fixture_grant_id')==g['grant_id']:
            outcome=e.get('fixture_result',{})
            if outcome.get('status')=='synthetic_fixture_verified' and outcome.get('passed')==contract['expected_tests'] and outcome.get('source_manifest_sha256')==g['source_manifest'] and outcome.get('runner_sha256')==g['runner_sha256'] and outcome.get('source_receipt_id')==g['source_receipt_id'] and outcome.get('legacyApproval') is False and outcome.get('objective_complete') is False:
                return {'state':'synthetic_fixture_verified','dispatch':False,'fixture_verified':True,'grant_key':k}
            return {'state':'fixture_attempt_not_verified','dispatch':False,'grant_key':k}
    if isinstance(checkpoint,dict) and checkpoint.get('grant_key')==k and checkpoint.get('state') in ('dispatch_reserved','dispatch_uncertain','fixture_attempt_not_verified'):
        return {'state':'dispatch_uncertain','dispatch':False,'grant_key':k}
    return {'state':'dispatch_ready','dispatch':True,'grant_key':k,'grant':g}
