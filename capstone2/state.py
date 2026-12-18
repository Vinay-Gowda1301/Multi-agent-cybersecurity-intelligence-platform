from typing import TypedDict, Any
class AgentState(TypedDict, total=False):
    question: str
    user_id: str
    thread_id: str
    task_type: str
    policy_evidence: list[dict]
    threat_evidence: list[dict]
    control_mapping: str
    risk_assessment: str
    draft_report: str
    verification: str
    approved: bool
    approval_feedback: str
    final_report: str
    errors: list[str]
    trace: list[dict]
