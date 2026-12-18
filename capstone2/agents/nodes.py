import json
from capstone2.agents.llm import complete
from capstone2.tools.rag import search_policy
from capstone2.tools.threat_intel import search_cisa_kev
def _trace(state, agent, status, detail=""):
    return (state.get("trace", []) + [{"agent":agent,"status":status,"detail":detail[:500]}])[-40:]
def supervisor(state):
    q=state["question"]
    task="security assessment" if any(x in q.lower() for x in ["assess","audit","gap","risk","compliance"]) else "policy question"
    return {"task_type":task,"trace":_trace(state,"Supervisor","completed",f"Classified request as {task}; delegated to specialist agents.")}
def policy_researcher(state):
    try:
        ev=search_policy(state["question"],top_k=7)
        return {"policy_evidence":ev,"trace":_trace(state,"Policy Research","completed",f"Retrieved {len(ev)} evidence chunks.")}
    except Exception as e:
        return {"policy_evidence":[],"errors":state.get("errors",[])+[f"RAG: {e}"],"trace":_trace(state,"Policy Research","error",str(e))}
def threat_intelligence(state):
    data=search_cisa_kev(state["question"],limit=8)
    return {"threat_evidence":data,"trace":_trace(state,"Threat Intelligence","completed",f"CISA KEV matches/results: {len(data)}.")}
def control_mapper(state):
    ev=state.get("policy_evidence",[])
    context="\n\n".join(f"{x.get('document')} p.{x.get('page')} {x.get('section')}: {x.get('text','')}" for x in ev)[:18000]
    answer=complete("You are a cybersecurity control-mapping specialist. Map findings only to controls supported by supplied evidence. If control IDs are absent, do not invent them. Distinguish direct evidence from suggested mapping.",f"Request: {state['question']}\nEvidence:\n{context}\nProvide a table-like list of issue, framework/control reference, evidence, and confidence/limitations.")
    return {"control_mapping":answer,"trace":_trace(state,"Control Mapping","completed","Mapped request to retrieved framework evidence.")}
def risk_assessor(state):
    prompt=f"Request: {state['question']}\nControl mapping: {state.get('control_mapping','')}\nThreat intelligence: {json.dumps(state.get('threat_evidence',[]),default=str)[:10000]}"
    answer=complete("You are a cautious cybersecurity risk analyst. Provide qualitative likelihood, impact, priority and rationale. Do not claim a confirmed breach or compliance status without evidence. Label assumptions.",prompt)
    return {"risk_assessment":answer,"trace":_trace(state,"Risk Assessment","completed","Prepared evidence-qualified risk analysis.")}
def report_generator(state):
    evidence="\n".join(f"- {x.get('source')} | PDF page {x.get('page')} | {x.get('section')} | {x.get('text','')[:900]}" for x in state.get('policy_evidence',[]))
    prompt=f"User request: {state['question']}\nPolicy evidence:\n{evidence}\nControl mapping:\n{state.get('control_mapping','')}\nRisk assessment:\n{state.get('risk_assessment','')}\nThreat data:\n{json.dumps(state.get('threat_evidence',[]),default=str)[:8000]}"
    report=complete("You write a professional preliminary cybersecurity assessment. Include executive summary, scope, methodology, findings, control mapping, risk priorities, recommendations, evidence references, limitations and next steps. Never describe this as certification or definitive compliance audit.",prompt)
    return {"draft_report":report,"trace":_trace(state,"Report Generation","completed","Generated preliminary evidence-linked report.")}
def verifier(state):
    report=state.get('draft_report','')
    result=complete("You are an independent verification agent. Identify unsupported claims, invented control identifiers, missing citations, stale/weak threat data, contradictions and overconfident compliance statements. Return PASS only if no material issue; otherwise list precise corrections.",f"Question: {state['question']}\nEvidence count: {len(state.get('policy_evidence',[]))}\nDraft:\n{report}")
    return {"verification":result,"final_report":report,"trace":_trace(state,"Verifier","completed",result)}
def approval_gate(state):
    from langgraph.types import interrupt
    decision=interrupt({"type":"human_approval","message":"Review the generated preliminary assessment before finalising.","draft_report":state.get('final_report',''),"verification":state.get('verification','')})
    approved=bool(decision.get('approved',False)) if isinstance(decision,dict) else bool(decision)
    feedback=decision.get('feedback','') if isinstance(decision,dict) else ''
    if approved:
        return {"approved":True,"approval_feedback":feedback,"trace":_trace(state,"Human Approval","approved",feedback)}
    return {"approved":False,"approval_feedback":feedback,"trace":_trace(state,"Human Approval","rejected",feedback)}
def finalise(state):
    if state.get('approved'):
        return {"final_report":state.get('final_report','')+"\n\n---\nHuman review: APPROVED. This remains a preliminary AI-assisted assessment; validate findings with qualified personnel." ,"trace":_trace(state,"Workflow","completed","Human approved report.")}
    return {"final_report":"Report not approved. Feedback: "+state.get('approval_feedback','Please revise.'),"trace":_trace(state,"Workflow","stopped","Human did not approve report.")}
