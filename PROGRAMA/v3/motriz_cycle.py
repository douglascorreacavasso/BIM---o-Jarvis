"""Read-only workflow projection for the MOTRIZ cycle.
Native processor/campaign completion is a receipt for one bounded operation,
not proof that all mined knowledge has been absorbed or published.
No imports of source files, credentials or execution endpoints.
"""
QUEUE_STATES = ("descoberto", "selecionado", "melhorado", "testado", "aprovado",
                "registrado", "publicado", "hold")
ACTIVE = {"running", "starting", "request_sent", "pause_requested"}
WAITING = {"waiting_resources", "waiting_ui_authorization", "waiting_native_version",
           "waiting_native_api", "paused", "paused_supervision", "paused_recovery",
           "held", "error"}


def _count(value):
    return value if type(value) is int and value >= 0 else None


def _counts(motriz):
    q = motriz.get("queue_counts")
    total = _count(motriz.get("queue_total"))
    # A missing stage, unknown disposition, or inconsistent accounting may
    # conceal work. Do not silently fill missing counts with zeros.
    if not isinstance(q, dict) or set(q) != set(QUEUE_STATES):
        return None, total
    values = {k: _count(q[k]) for k in QUEUE_STATES}
    if None in values.values() or total is None or sum(values.values()) != total:
        return None, total
    return values, total


def project_cycle(mining, motriz):
    """Derive a conservative workflow status and audit counts, not a dispatch.

    UI phases are explicit. No completion is claimed in schema /1: there is no
    authenticated end-to-end receipt linking a terminal source snapshot with
    intake coverage, reviewed holds, semantic deduplication, factory handoffs
    and remote commit verification. Preserve the underlying phase unchanged.
    """
    mining = mining if isinstance(mining, dict) else {}
    motriz = motriz if isinstance(motriz, dict) else {}
    native = motriz.get("phase", "unknown")
    native = native if isinstance(native, str) else "unknown"
    source = mining.get("phase", "unknown")
    source = source if isinstance(source, str) else "unknown"
    campaign = motriz.get("campaign")
    campaign = campaign if isinstance(campaign, dict) else {}
    q, total = _counts(motriz)
    result = {"schema": "bim-motriz-cycle-observation/1",
              "native_phase": native, "campaign_status": campaign.get("status"),
              "campaign_remaining": _count(campaign.get("remaining")),
              "source_phase": source, "queue_counts": q, "queue_total": total,
              "cycle_complete": False, "dispatch_authorized": False,
              "publication_authorized": False, "next_required": [],
              "intake_coverage_verified": False,
              "factory_handoffs_verified": False, "remote_publication_verified": False}
    if q is not None:
        result["unresolved"] = sum(q[k] for k in QUEUE_STATES if k != "publicado")
        result["pending_review"] = q["descoberto"] + q["hold"]
        result["pending_validation"] = q["selecionado"] + q["melhorado"] + q["testado"]
        result["pending_registration"] = q["aprovado"]
        result["pending_publication"] = q["registrado"]
    else:
        result.update(unresolved=None, pending_review=None, pending_validation=None,
                      pending_registration=None, pending_publication=None)
    if native in ACTIVE:
        result.update(phase=native, reason="Operação nativa em curso; ciclo permanece aberto.")
    elif native in WAITING:
        result.update(phase=native, reason="Preservar espera, pausa ou falha nativa; não repetir ações.")
    elif native not in {"idle", "completed"}:
        result.update(phase="waiting_cycle_evidence",
                      reason="Estado nativo do ciclo não confirmado.")
    elif q is None:
        result.update(phase="waiting_cycle_evidence",
                      reason="Contabilidade integral da fila não comprovada.")
    elif result["unresolved"]:
        result.update(phase="waiting_cycle_review",
                      reason="Fila não concluída; campanha/lote encerrado não encerra o ciclo.")
    elif source != "completed":
        result.update(phase="waiting_mining",
                      reason="Aguardando novas entradas da mineração; não fechar o ciclo.")
    else:
        result.update(phase="waiting_cycle_evidence",
                      reason="Mineração/filas observadas sem pendência, falta recibo integral do ciclo.")
    actions = result["next_required"]
    if source != "completed":
        actions.append("await_and_reconcile_new_mining_receipts")
    if q is None:
        actions.append("verify_native_queue_accounting")
    else:
        if q["descoberto"] or q["hold"]:
            actions.append("qualify_provenance_contract_test_and_semantic_dedup")
        if result["pending_validation"]:
            actions.append("validate_candidate_against_existing_capabilities")
        if q["aprovado"]:
            actions.append("register_native_candidate_with_proof")
        if q["registrado"]:
            actions.append("request_publication_review_and_verify_remote_commit")
    if result["campaign_remaining"] == 0 and result["unresolved"]:
        actions.append("authorize_new_bounded_campaign_for_eligible_work")
    actions.extend(["verify_miner_to_motor_intake_coverage",
                    "verify_receipts_for_rules_formulas_recipes_metacognition",
                    "verify_native_registry_and_sanitized_remote_publication"])
    return result
