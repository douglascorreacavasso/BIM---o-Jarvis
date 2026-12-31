"""Evidence-gated objective reducer, separate from step/round status.
Adapters must authenticate and scope evidence before constructing this internal object.
This module does not dispatch, publish, install or grant approval.
"""
import hashlib,json,re
from dataclasses import dataclass
@dataclass(frozen=True)
class Evidence:
    kind:str
    objective_id:str
    candidate_id:str
    digest:str
    source_manifest:str
    verified_by_native_adapter:bool
    passed:bool
    independent:bool=False
    functional:bool=False
    final:bool=False

def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()

def decide(*,objective_id,candidate_id,source_manifest,proofs=(),review_registered=False,review_available=False,
           review_authorized=False,source_verified=False,source_is_hold=False,legacy_hold=False,
           contract_complete=False,objective_kind='generic_review',fixture_state=None,work_active=False,work_available=False,work_authorized=False,
           publication_required=False,publication_available=False,publication_authorized=False,
           motriz_idea_available=False,motriz_idea_authorized=False,motriz_idea_state=None,previous=None):
    """Return a proposed next action; no operation. Evidence supplied by adapters only."""
    hex64=lambda x:isinstance(x,str) and bool(re.fullmatch(r'[a-f0-9]{64}',x))
    valid=[p for p in proofs if type(p) is Evidence and p.verified_by_native_adapter is True and p.passed is True
           and p.objective_id==objective_id and p.candidate_id==candidate_id and p.source_manifest==source_manifest
           and hex64(source_manifest) and hex64(p.digest)]
    # A proof for one stage cannot be recycled as another kind.
    ambiguous={p.digest for p in valid if len({q.kind for q in valid if q.digest==p.digest})>1}
    valid=[p for p in valid if p.digest not in ambiguous]
    independent=any(p.kind=='independent_test' and p.independent is True for p in valid)
    function=any(p.kind=='functional_acceptance' and p.functional is True and p.final is True for p in valid)
    published=any(p.kind=='publication' and p.final is True for p in valid)
    delivered=review_registered is True and source_verified is True and source_is_hold is False and contract_complete is True and independent and function and (not publication_required or published)
    facts={'objective_kind':objective_kind,'fixture_state':fixture_state,'motriz_idea_state':motriz_idea_state,'review_registered':bool(review_registered),'source_verified':bool(source_verified),'source_is_hold':bool(source_is_hold),
           'legacy_hold':bool(legacy_hold),'contract_complete':bool(contract_complete),'work_active':bool(work_active),
           'independent_test_verified':independent,'functional_acceptance_verified':function,'publication_verified':published,
           'publication_required':bool(publication_required),'verified_proofs':sorted({p.digest for p in valid})}
    if motriz_idea_state is None:facts.pop('motriz_idea_state',None)
    key=fingerprint([objective_id,candidate_id,source_manifest,facts])
    prior=previous or {};cycles=min(3,prior.get('same_cycles',0)+1) if prior.get('fingerprint')==key and type(prior.get('same_cycles')) is int else 1
    if not review_registered:
        state,action=('review_ready','admit_project_review') if review_available and review_authorized else ('authorization_required','request_review_authorization') if review_available else ('capability_missing','request_native_review_capability')
    elif source_is_hold:state,action='security_hold','preserve_security_hold'
    elif delivered:state,action='completed','none'
    elif not source_verified:state,action='source_evidence_missing','inspect_independent_source_association'
    elif not contract_complete and objective_kind=='motriz_motor_contract':
        # A proposal is not a candidate motor, admission or publication. Native capability must exist.
        if motriz_idea_state=='awaiting_semantic_contract':state,action='awaiting_semantic_contract','request_semantic_descriptor'
        elif motriz_idea_state=='proposal_for_review':state,action='proposal_for_review','request_separate_native_review'
        elif motriz_idea_state=='abstained_no_exact_native_proposal':state,action='idea_review_required','reconsider_structural_proposal'
        elif not motriz_idea_available:state,action='capability_missing','prepare_nonexecutable_idea_proposal'
        elif not motriz_idea_authorized:state,action='authorization_required','prepare_nonexecutable_idea_proposal'
        else:state,action='idea_ready','submit_nonexecutable_idea'
    elif not contract_complete:state,action='contract_incomplete','request_native_objective_contract'
    elif objective_kind=='independent_source_validation' and fixture_state=='awaiting_authorization':state,action='authorization_required','request_synthetic_fixture_authorization'
    elif objective_kind=='independent_source_validation' and fixture_state in ('dispatch_uncertain','fixture_attempt_not_verified'):state,action='fixture_review_required','reconcile_fixture_checkpoint'
    elif work_active:state,action='working','reconcile_native_progress'
    elif not independent or not function:
        state,action=('work_ready','dispatch_authorized_native_work') if work_available and work_authorized else ('authorization_required','request_work_authorization') if work_available else ('functional_proof_missing','request_native_functional_proof_capability')
    elif publication_required and not published:
        state,action=('publication_ready','dispatch_authorized_publication') if publication_available and publication_authorized else ('authorization_required','request_publication_authorization') if publication_available else ('publication_proof_missing','request_native_publication_capability')
    else:state,action='evidence_missing','request_verified_evidence'
    replan_due=cycles>=3 and not delivered and state not in ('security_hold','authorization_required') and action!='none'
    return {'schema':'bim.project-objective-plan/1','objective_id':objective_id,'candidate_id':candidate_id,
            'fingerprint':key,'same_cycles':cycles,'state':state,'next_action':action,'invoke_manager':replan_due,
            'objective_complete':delivered,'facts':facts,'legacyApproval':False,'execution_authorized':False,
            'proposal_only':True,'missing_adapters':[] if delivered else [x for x in (
              None if review_registered or review_available else 'native_review',
              None if objective_kind!='motriz_motor_contract' or contract_complete or motriz_idea_available else 'motriz_nonexecutable_idea',
              None if independent and function or work_available else 'native_functional_proof',
              None if not publication_required or published or publication_available else 'native_publication_proof') if x]}
