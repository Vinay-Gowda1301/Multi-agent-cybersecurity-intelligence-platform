from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from capstone2.state import AgentState
from capstone2.agents import nodes
from capstone2.settings import CHECKPOINT_PATH
CHECKPOINT_PATH.parent.mkdir(parents=True,exist_ok=True)
def build_graph(checkpointer=None):
    g=StateGraph(AgentState)
    for name,fn in [("supervisor",nodes.supervisor),("policy_researcher",nodes.policy_researcher),("threat_intelligence",nodes.threat_intelligence),("control_mapper",nodes.control_mapper),("risk_assessor",nodes.risk_assessor),("report_generator",nodes.report_generator),("verifier",nodes.verifier),("approval_gate",nodes.approval_gate),("finalise",nodes.finalise)]: g.add_node(name,fn)
    g.add_edge(START,"supervisor")
    g.add_edge("supervisor","policy_researcher")
    g.add_edge("policy_researcher","threat_intelligence")
    g.add_edge("threat_intelligence","control_mapper")
    g.add_edge("control_mapper","risk_assessor")
    g.add_edge("risk_assessor","report_generator")
    g.add_edge("report_generator","verifier")
    g.add_edge("verifier","approval_gate")
    g.add_edge("approval_gate","finalise")
    g.add_edge("finalise",END)
    return g.compile(checkpointer=checkpointer)
def open_workflow():
    # Context manager keeps SQLite connection alive for app lifetime.
    saver_cm=SqliteSaver.from_conn_string(str(CHECKPOINT_PATH))
    saver=saver_cm.__enter__()
    return build_graph(saver), saver_cm
