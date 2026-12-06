import streamlit as st
from datetime import datetime
import db
import agent
import tools

st.set_page_config(page_title="ResolveAI | Autonomous IT Service Desk", page_icon="⚡", layout="wide")
db.init_db()

if "ticket_id" not in st.session_state:
    st.session_state.ticket_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "telemetry" not in st.session_state:
    st.session_state.telemetry = tools.get_device_telemetry()

# Top Enterprise Header
st.markdown("## ⚡ ResolveAI — Autonomous Tier-1 IT Service Desk")
st.caption("Zero-Touch Endpoint Remediation • Automated SLA Escalation Window • Context-Rich Tier-2 Handoff")

tab1, tab2, tab3 = st.tabs(["🖥️ Employee Self-Healing Portal", "🚨 Tier-2 Engineer Queue", "📊 SLA & Automation Analytics"])

def handle_user_input(prompt_text: str, emp_name: str):
    st.session_state.messages.append({"role": "user", "content": prompt_text})

    if st.session_state.ticket_id is None:
        triage = agent.triage_issue(prompt_text, st.session_state.telemetry)
        tid = db.create_ticket(emp_name, prompt_text, triage["category"], triage["priority"])
        st.session_state.ticket_id = tid

        if triage["immediate_escalate"]:
            ticket = db.get_ticket(tid)
            packet = agent.generate_handoff_packet(ticket, st.session_state.telemetry, triage["escalation_reason"])
            db.escalate_ticket(tid, packet)
            reply = (
                f"🚨 **Immediate Tier-2 Escalation Triggered (Ticket #{tid})**\n\n"
                f"**Policy Trigger:** {triage['escalation_reason']}\n\n"
                f"Endpoint telemetry for `{st.session_state.telemetry['hostname']}` has been packaged and routed to a human engineer."
            )
            st.session_state.messages.append({"role": "assistant", "content": reply})
            return

    res = agent.process_turn(st.session_state.ticket_id, prompt_text, st.session_state.messages, st.session_state.telemetry)
    st.session_state.messages.append({"role": "assistant", "content": res["reply"], "exec_log": res["exec_log"]})

# ==================== TAB 1: EMPLOYEE PORTAL ====================
with tab1:
    left_col, right_col = st.columns([2.2, 1])

    with right_col:
        with st.container(border=True):
            st.markdown("#### 💻 Auto-Detected Endpoint Context")
            emp_name = st.text_input("Employee ID / Name", value="Anshul Malviya")
            tel = st.session_state.telemetry
            st.code(f"Host: {tel['hostname']}\nOS:   {tel['os']}\nIP:   {tel['ip_address']}\nIAM:  {tel['ad_account_status']}", language="yaml")

        with st.container(border=True):
            st.markdown("#### 🎫 Live SLA & Escalation Monitor")
            if st.session_state.ticket_id:
                t = db.get_ticket(st.session_state.ticket_id)
                deadline = datetime.fromisoformat(t["sla_deadline"])
                secs_left = max(0, int((deadline - datetime.now()).total_seconds()))
                mins, secs = divmod(secs_left, 60)

                st.metric("Ticket Status", f"#{t['ticket_id']} • {t['status']}")
                st.write(f"**Category:** `{t['category']}` | **Priority:** `{t['priority']}`")
                st.write(f"**Auto-Fix Attempts:** `{t['attempt_count']} / {t['max_attempts']}`")
                st.write(f"**Escalation Window Remaining:** `{mins:02d}:{secs:02d}`")

                if t["status"] == "OPEN":
                    c_ok, c_esc = st.columns(2)
                    if c_ok.button("✅ Fixed! Close Ticket", type="primary", use_container_width=True):
                        db.resolve_ticket(t["ticket_id"])
                        st.rerun()
                    if c_esc.button("⚠️ Still Broken", use_container_width=True):
                        handle_user_input("Still not working, escalate to engineer", emp_name)
                        st.rerun()
            else:
                st.info("No active incident. Select a quick-trigger or describe an issue.")

            if st.button("🔄 New Incident Session", use_container_width=True):
                st.session_state.ticket_id = None
                st.session_state.messages = []
                st.rerun()

    with left_col:
        st.markdown("**⚡ One-Click Incident Simulation (Auto-Remediated by AI Agent):**")
        q1, q2, q3, q4 = st.columns(4)
        if q1.button("🌐 Wi-Fi / DNS Drop", use_container_width=True):
            handle_user_input("My internet and DNS resolution keep dropping.", emp_name)
            st.rerun()
        if q2.button("🖨️ Print Queue Stuck", use_container_width=True):
            handle_user_input("My office printer queue is frozen and won't print.", emp_name)
            st.rerun()
        if q3.button("🔒 Account Locked", use_container_width=True):
            handle_user_input("I am locked out of my Active Directory account.", emp_name)
            st.rerun()
        if q4.button("💥 Hardware Fault", use_container_width=True):
            handle_user_input("My laptop charging port is sparking and physically damaged.", emp_name)
            st.rerun()

        st.divider()

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("exec_log"):
                    with st.expander("🛠️ View Autonomous Execution Console Output", expanded=True):
                        st.code(msg["exec_log"], language="bash")

        if user_input := st.chat_input("Or type any IT issue (e.g., 'SAP GUI keeps freezing')..."):
            with st.spinner("Agent inspecting endpoint & executing remediation..."):
                handle_user_input(user_input, emp_name)
            st.rerun()

# ==================== TAB 2: TIER-2 QUEUE ====================
with tab2:
    st.subheader("🚨 Tier-2 Engineering Escalation Queue")
    escalated = [t for t in db.get_all_tickets() if t["status"] == "ESCALATED"]
    if not escalated:
        st.success("Queue empty — Tier-1 Autonomous Agent has resolved all incidents within SLA.")
    for t in escalated:
        with st.container(border=True):
            st.markdown(f"### Ticket #{t['ticket_id']} — {t['category']} ({t['priority']}) | Employee: {t['user_name']}")
            st.markdown(t["handoff_packet"])
            if st.button(f"Mark Ticket #{t['ticket_id']} Resolved by Tier-2", key=f"t2_{t['ticket_id']}"):
                db.resolve_ticket(t["ticket_id"])
                st.rerun()

# ==================== TAB 3: ANALYTICS ====================
with tab3:
    st.subheader("📊 Tier-1 Automation & Escalation Metrics")
    all_t = db.get_all_tickets()
    if not all_t:
        st.info("Trigger an incident in Tab 1 to view live metrics.")
    else:
        total = len(all_t)
        res_count = sum(1 for t in all_t if t["status"] == "RESOLVED")
        esc_count = sum(1 for t in all_t if t["status"] == "ESCALATED")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Incidents", total)
        m2.metric("Tier-1 Auto-Resolved", res_count)
        m3.metric("Escalated to Tier-2", esc_count)
        m4.metric("Zero-Touch Containment", f"{round((res_count/total)*100)}%")
        st.dataframe(all_t, use_container_width=True)