from __future__ import annotations
import json, uuid, re, io
from datetime import datetime
import streamlit as st
from openai import OpenAI
from langgraph.types import Command
from capstone2.settings import OPENAI_API_KEY, CHAT_MODEL
from capstone2.graph.workflow import open_workflow
from capstone2.database.history import save_assessment, list_assessments
from capstone2.tools.threat_intel import search_cisa_kev, search_nvd
from capstone2.tools.document_manager import index_pdf, list_uploaded_documents

st.set_page_config(page_title="Cybersecurity Intelligence Platform", page_icon="🛡️", layout="wide")

# -------------------- Styling --------------------
st.markdown("""
<style>
:root { color-scheme: dark; }
.block-container {padding-top:1.4rem; max-width:1450px;}
[data-testid="stAppViewContainer"] {background:linear-gradient(145deg,#07111f 0%,#0b1728 55%,#101d30 100%);}
[data-testid="stSidebar"] {background:#091321; border-right:1px solid #24364d;}
.hero {padding:1.3rem 1.5rem;border:1px solid #29425e;border-radius:18px;background:linear-gradient(120deg,#10243a,#132d43);margin-bottom:1rem;}
.hero h1 {margin:0;color:#f2f7ff;font-size:2rem;}
.hero p {color:#a9bfd4;margin:.35rem 0 0 0;}
.metric {background:#12263a;border:1px solid #29445e;border-radius:14px;padding:15px 18px;}
.metric .label {font-size:.78rem;color:#a8bfd5;text-transform:uppercase;letter-spacing:.08em;}
.metric .value {font-size:1.7rem;color:#f4f8ff;font-weight:700;}
.agent {border-left:3px solid #29b6ad;padding:.4rem .8rem;margin:.3rem 0;background:#102238;border-radius:5px;}
.small-muted {color:#9bb0c5;font-size:.88rem;}
.stButton>button {border-radius:9px;}
</style>
<div class="hero"><h1>Cybersecurity Intelligence & Compliance Platform</h1><p>Multi-agent investigations · Evidence-grounded RAG · Live public threat intelligence · Human approval · Voice interface</p></div>
""", unsafe_allow_html=True)

if not OPENAI_API_KEY:
    st.error("OPENAI_API_KEY is not configured. Add it to .env before using AI, voice transcription or document indexing.")

@st.cache_resource
def get_workflow():
    return open_workflow()

try:
    if "workflow_bundle" not in st.session_state:
        st.session_state.workflow_bundle = get_workflow()
    app, _saver_cm = st.session_state.workflow_bundle
except Exception as exc:
    st.error(f"Workflow could not start: {type(exc).__name__}: {exc}")
    st.stop()

if "thread_id" not in st.session_state: st.session_state.thread_id = str(uuid.uuid4())
if "pending" not in st.session_state: st.session_state.pending = False
if "last_result" not in st.session_state: st.session_state.last_result = None
if "question_draft" not in st.session_state: st.session_state.question_draft = ""
USER_ID = "local-analyst"

# -------------------- Sidebar --------------------
with st.sidebar:
    st.markdown("### Investigation workspace")
    st.caption(f"Session: `{st.session_state.thread_id[:12]}`")
    if st.button("＋ New investigation", use_container_width=True):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.pending = False
        st.session_state.last_result = None
        st.session_state.question_draft = ""
        st.rerun()
    st.divider()
    st.markdown("### System status")
    st.success("Workflow graph loaded")
    st.caption("Local checkpointing: SQLite")
    st.caption("Knowledge store: ChromaDB")
    st.caption(f"Chat model: {CHAT_MODEL}")
    st.divider()
    st.markdown("### Recent assessments")
    try:
        for row in list_assessments(USER_ID, 8):
            with st.expander(f"#{row['id']} · {row['question'][:42]}"):
                st.caption(str(row.get("created_at", "")))
                st.markdown((row.get("report") or "")[:1800])
                st.download_button("Download saved report", row.get("report") or "", file_name=f"assessment_{row['id']}.md", key=f"saved_{row['id']}")
    except Exception as exc:
        st.caption(f"History is not available: {exc}")

st.info("For preliminary research and decision support only. This platform does not certify compliance, confirm compromise, or replace a qualified security assessment.")

# -------------------- Tabs --------------------
tabs = st.tabs(["Overview", "AI Investigation", "Threat Intelligence", "Knowledge Base", "Reports & History", "Evaluation & Settings"])

# Overview
with tabs[0]:
    try: reports = list_assessments(USER_ID, 500)
    except Exception: reports = []
    total = len(reports)
    docs = list_uploaded_documents()
    try:
        import chromadb
        from capstone2.settings import ROOT
        coll = chromadb.PersistentClient(path=str(ROOT / "data" / "chroma")).get_or_create_collection("cybersecurity_policy")
        vector_count = coll.count()
    except Exception: vector_count = "—"
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Saved investigations", "Indexed vectors", "Uploaded PDFs", "Workflow agents"], [total, vector_count, len(docs), 7]):
        with col: st.markdown(f'<div class="metric"><div class="label">{label}</div><div class="value">{value}</div></div>', unsafe_allow_html=True)
    st.subheader("Platform capabilities")
    cap_cols = st.columns(3)
    capability_cards = [
        ("Agentic analysis", "Supervisor, policy research, threat intelligence, control mapping, risk assessment, report generation and verification."),
        ("Evidence-grounded RAG", "Hybrid retrieval with source metadata, document references and page-level evidence."),
        ("Human oversight", "Workflow checkpoint and reviewer approval before an assessment is finalised."),
        ("Threat intelligence", "Public CISA Known Exploited Vulnerabilities catalogue and NIST NVD CVE API."),
        ("Voice interface", "Record a question, transcribe it, and listen to generated assessment summaries."),
        ("Knowledge management", "Upload text-based PDF references and index them into the local vector collection.")]
    for i,(head,body) in enumerate(capability_cards):
        with cap_cols[i%3]:
            with st.container(border=True): st.markdown(f"**{head}**"); st.write(body)
    st.subheader("Latest activity")
    if reports:
        for r in reports[:5]: st.write(f"**#{r['id']}** · {r['question']} · {r.get('created_at','')}")
    else: st.caption("No completed assessments saved yet.")

# AI Investigation
with tabs[1]:
    st.subheader("AI-powered cybersecurity investigation")
    st.write("Describe a policy question, threat investigation, control-mapping task or preliminary compliance review.")
    audio_col1, audio_col2 = st.columns([1,2])
    with audio_col1:
        voice_recording = st.audio_input("Record your question", key="voice_question")
        if voice_recording and st.button("Transcribe voice", key="transcribe_voice"):
            try:
                client = OpenAI(api_key=OPENAI_API_KEY)
                audio_file = io.BytesIO(voice_recording.getvalue())
                audio_file.name = "voice_question.wav"
                transcript = client.audio.transcriptions.create(model="whisper-1", file=audio_file)
                st.session_state.question_draft = transcript.text
                st.success("Voice transcription added to the question field.")
            except Exception as exc: st.error(f"Transcription failed: {exc}")
    with audio_col2:
        st.markdown("**Try a sample request**")
        samples = [
            "Assess access-control risks against NIST SP 800-53 and identify evidence-backed gaps.",
            "Explain the security impact of CVE-2024-3400 and map it to relevant controls.",
            "Compare our asset-management requirements with CIS Controls v8 and NIST CSF 2.0."]
        for i, sample in enumerate(samples):
            if st.button(sample, key=f"sample_{i}", use_container_width=True): st.session_state.question_draft = sample
    question = st.text_area("Investigation request", key="question_draft", height=125, placeholder="Describe the system, policy, vulnerability or control area you want to investigate...")
    run_col, clear_col = st.columns([1,5])
    with run_col: run = st.button("Run 7-agent workflow", type="primary", disabled=st.session_state.pending, use_container_width=True)
    if run:
        if len(question.strip()) < 8: st.warning("Please enter a more detailed request.")
        else:
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            try:
                with st.spinner("Agents are researching, mapping controls, assessing risk and verifying the draft..."):
                    result = app.invoke({"question": question.strip(), "user_id": USER_ID, "thread_id": st.session_state.thread_id, "trace": [], "errors": []}, config=config)
                st.session_state.last_result = result
                snapshot = app.get_state(config)
                st.session_state.pending = bool(snapshot and snapshot.next)
                st.rerun()
            except Exception as exc: st.error(f"Workflow failed: {type(exc).__name__}: {exc}")
    result = st.session_state.last_result
    if result:
        st.divider(); st.subheader("Agent execution trace")
        for item in result.get("trace", []):
            st.markdown(f'<div class="agent"><b>{item.get("agent","Agent")}</b> · {item.get("status","")}<br><span class="small-muted">{item.get("detail","")}</span></div>', unsafe_allow_html=True)
        if result.get("errors"):
            with st.expander("Workflow warnings"): st.write(result["errors"])
        with st.expander(f"Policy evidence ({len(result.get('policy_evidence', []))} passages)", expanded=False):
            for ev in result.get("policy_evidence", []):
                st.markdown(f"**{ev.get('document') or ev.get('source')} · page {ev.get('page')} · {ev.get('section')}**")
                st.write(ev.get("text", ""))
        with st.expander("Threat intelligence evidence", expanded=False): st.json(result.get("threat_evidence", []))
        with st.expander("Control mapping and risk analysis", expanded=False):
            st.markdown("**Control mapping**"); st.markdown(result.get("control_mapping", "Not available"))
            st.markdown("**Risk assessment**"); st.markdown(result.get("risk_assessment", "Not available"))
        st.subheader("Draft assessment")
        draft = result.get("final_report") or result.get("draft_report", "")
        st.markdown(draft or "No report was generated.")
        if st.session_state.pending:
            st.warning("Workflow paused: reviewer approval is required before finalisation.")
            feedback = st.text_area("Reviewer feedback (optional)", key="review_feedback")
            approve_col, reject_col = st.columns(2)
            if approve_col.button("Approve and finalise", type="primary"):
                try:
                    with st.spinner("Resuming checkpointed workflow..."):
                        resumed = app.invoke(Command(resume={"approved": True, "feedback": feedback}), config={"configurable": {"thread_id": st.session_state.thread_id}})
                    st.session_state.last_result = resumed; st.session_state.pending = False
                    save_assessment(st.session_state.thread_id, USER_ID, resumed.get("question", question), resumed.get("final_report", ""))
                    st.success("Assessment approved and saved."); st.rerun()
                except Exception as exc: st.error(f"Approval resume failed: {exc}")
            if reject_col.button("Reject / request revision"):
                try:
                    resumed = app.invoke(Command(resume={"approved": False, "feedback": feedback or "Please revise the assessment."}), config={"configurable": {"thread_id": st.session_state.thread_id}})
                    st.session_state.last_result = resumed; st.session_state.pending = False; st.rerun()
                except Exception as exc: st.error(f"Could not resume workflow: {exc}")
        else:
            report = result.get("final_report", "")
            if report:
                st.download_button("Download Markdown report", report, file_name="cybersecurity_assessment.md", mime="text/markdown")
                st.download_button("Download report as text", report, file_name="cybersecurity_assessment.txt", mime="text/plain")
                if st.button("Save this assessment to history"):
                    save_assessment(st.session_state.thread_id, USER_ID, result.get("question", question), report)
                    st.success("Assessment saved.")
                if st.button("🔊 Listen to report summary"):
                    try:
                        client = OpenAI(api_key=OPENAI_API_KEY)
                        summary_text = re.sub(r"[#*_`>]", "", report)[:3500]
                        audio = client.audio.speech.create(model="tts-1", voice="alloy", input=summary_text)
                        st.audio(audio.content, format="audio/mp3")
                    except Exception as exc: st.error(f"Text-to-speech failed: {exc}")
        st.caption("Voice uses OpenAI speech services and may incur API usage charges. Browser microphone permission is required.")

# Threat Intelligence
with tabs[2]:
    st.subheader("Public threat intelligence centre")
    cve_col, keyword_col = st.columns([1,2])
    with cve_col: cve_id = st.text_input("CVE identifier", placeholder="CVE-2024-3400")
    with keyword_col: keyword = st.text_input("Or search NVD by keyword", placeholder="Cisco VPN, Microsoft Exchange, Linux kernel...")
    if st.button("Search NIST NVD", type="primary"):
        with st.spinner("Querying the public NVD CVE API..."):
            nvd_results = search_nvd(cve_id=cve_id, keyword=keyword, limit=10)
        st.session_state.nvd_results = nvd_results
    for item in st.session_state.get("nvd_results", []):
        if "error" in item: st.error(item["error"]); continue
        cve = item.get("cve", {})
        descriptions = cve.get("descriptions", [])
        desc = next((x.get("value", "") for x in descriptions if x.get("lang") == "en"), "No English description supplied.")
        metrics = cve.get("metrics", {})
        severity = "Not provided"
        for key in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30"):
            if metrics.get(key):
                cv = metrics[key][0].get("cvssData", {})
                severity = f"{cv.get('baseSeverity','Unknown')} · {cv.get('baseScore','N/A')}"; break
        with st.container(border=True):
            st.markdown(f"**{cve.get('id','CVE')}** · {severity}")
            st.write(desc)
            st.caption(f"Published: {cve.get('published','Unknown')} · Last modified: {cve.get('lastModified','Unknown')}")
    st.divider(); st.subheader("CISA Known Exploited Vulnerabilities catalogue")
    kev_query = st.text_input("Search CISA KEV", placeholder="Cisco, Fortinet, Windows, CVE-2024...")
    if st.button("Search CISA KEV"):
        with st.spinner("Fetching CISA KEV catalogue..."):
            st.session_state.kev_results = search_cisa_kev(kev_query or "CVE", limit=15)
    for item in st.session_state.get("kev_results", []):
        if item.get("error"): st.error(item["error"]); continue
        with st.container(border=True):
            st.markdown(f"**{item.get('cveID','')}** — {item.get('vulnerabilityName','')}")
            st.write(item.get("shortDescription", ""))
            st.caption(f"Vendor/product: {item.get('vendorProject','')} / {item.get('product','')} · Added: {item.get('dateAdded','')} · Due: {item.get(' dueDate', item.get('dueDate',''))}")
    st.caption("Threat feeds are public sources. Validate applicability and patch guidance with the affected vendor and official advisory.")

# Knowledge Base
with tabs[3]:
    st.subheader("Knowledge base manager")
    st.write("Upload text-based PDF policies or standards to add their passages to the existing ChromaDB collection.")
    uploaded = st.file_uploader("Choose PDF documents", type=["pdf"], accept_multiple_files=True)
    if uploaded and st.button("Index selected PDFs", type="primary"):
        for file in uploaded:
            try:
                with st.spinner(f"Extracting and embedding {file.name}..."):
                    info = index_pdf(file)
                    import capstone2.tools.rag as rag_module
                    rag_module._retriever = None
                st.success(f"{info['filename']}: {info['pages']} pages, {info['chunks_indexed']} chunks indexed.")
            except Exception as exc: st.error(f"{file.name}: {type(exc).__name__}: {exc}")
    st.markdown("**Uploaded PDFs**")
    current_docs = list_uploaded_documents()
    if current_docs:
        for name in current_docs: st.write("📄", name)
    else: st.caption("No user-uploaded PDFs yet. The original CIS and NIST documents remain in the prebuilt knowledge base.")
    st.warning("Current upload support is for text-extractable PDFs. Scanned image-only PDFs require OCR. Uploaded document deletion is intentionally not exposed because removing vectors safely requires tracking shared chunk IDs.")

# Reports & History
with tabs[4]:
    st.subheader("Assessment history")
    try: history = list_assessments(USER_ID, 100)
    except Exception as exc: history = []; st.error(f"History database error: {exc}")
    if history:
        for row in history:
            with st.expander(f"#{row['id']} · {row['question'][:100]} · {row.get('created_at','')}"):
                st.markdown(row.get("report") or "No report content saved.")
                st.download_button("Download", row.get("report") or "", file_name=f"assessment_{row['id']}.md", key=f"hist_dl_{row['id']}")
    else: st.info("No saved assessments yet. Approve or save an investigation to populate this section.")

# Evaluation & Settings
with tabs[5]:
    st.subheader("Evaluation and operational settings")
    st.markdown("**Evaluation targets for the project**")
    metrics = [
        ("Retrieval quality", "Precision@K, Recall@K and Mean Reciprocal Rank (MRR) on a labelled question set."),
        ("Answer quality", "Faithfulness to retrieved evidence, answer relevance and citation correctness."),
        ("Agent workflow", "Task completion rate, verifier issue detection and human-review outcomes."),
        ("Threat intelligence", "CVE lookup success, source freshness and correct interpretation of severity."),
        ("Voice interface", "Transcription usability and human confirmation before running a voice-derived request.")]
    for h,b in metrics:
        with st.container(border=True): st.markdown(f"**{h}**"); st.write(b)
    st.markdown("**Configuration**")
    st.write({"Chat model": CHAT_MODEL, "Database": "SQLite local" if "sqlite" in __import__('capstone2.settings', fromlist=['DATABASE_URL']).DATABASE_URL else "Configured SQL database", "Checkpoint file": "data/capstone2_checkpoints.sqlite", "Vector store": "data/chroma"})
    st.caption("Keep API keys in .env only. Never commit .env, database files, uploaded sensitive policies or ChromaDB contents to GitHub.")
    st.markdown("**Known limitations**")
    st.write("Threat matching is keyword-oriented; it is not an enterprise asset scanner. Compliance findings are preliminary and depend on the evidence supplied. No automatic remediation or external write action is performed.")

st.markdown("---")
st.caption(f"Cybersecurity Intelligence Platform · Local development build · {datetime.now().strftime('%d %b %Y')}")
