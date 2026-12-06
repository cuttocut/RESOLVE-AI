import os
import json
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq
import db
import tools

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL_ID = "openai/gpt-oss-120b"

TOOL_MAP = {
    "fix_network_and_dns": tools.fix_network_and_dns,
    "fix_print_spooler": tools.fix_print_spooler,
    "remediate_app_freeze": tools.remediate_app_freeze,
    "unlock_ad_account": tools.unlock_ad_account,
}

def triage_issue(user_message: str, telemetry: dict) -> dict:
    prompt = f"""
    You are an Autonomous IT Helpdesk Triage Agent.
    Endpoint Telemetry: {json.dumps(telemetry)}
    User Issue: "{user_message}"

    Return ONLY valid JSON:
    {{
        "category": "Network | VPN | Printer | Software | Password/Account | Hardware",
        "priority": "P1 | P2 | P3",
        "immediate_escalate": true or false,
        "escalation_reason": "Reason if immediate_escalate is true, else empty string"
    }}
    Rules:
    - Set immediate_escalate = true ONLY for physical hardware failures (cracked screen, dead USB/charging port, overheating/smoke, BSOD hardware fault) or core server/firewall outages.
    - Otherwise set immediate_escalate = false so Tier-1 Agent can autonomously execute remediation.
    """
    resp = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.1,
    )
    return json.loads(resp.choices[0].message.content)

def generate_handoff_packet(ticket: dict, telemetry: dict, reason: str) -> str:
    prompt = f"""
    Generate a concise Tier-2 IT Engineering Escalation Packet.
    Ticket ID: #{ticket['ticket_id']} | User: {ticket['user_name']}
    Endpoint: {telemetry['hostname']} ({telemetry['os']}, IP: {telemetry['ip_address']})
    Category: {ticket['category']} | Priority: {ticket['priority']}
    Escalation Trigger: {reason}
    User Issue: {ticket['issue_summary']}
    Autonomous Execution Logs:
    {ticket['diagnostic_logs'] or 'Escalated immediately at triage due to hardware/privilege boundary.'}

    Include 4 bullet sections: **Root Issue**, **Endpoint Telemetry**, **Automated Actions Already Executed by AI**, and **Recommended Tier-2 Engineer Action**.
    """
    resp = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return resp.choices[0].message.content

def process_turn(ticket_id: int, user_message: str, chat_history: list, telemetry: dict) -> dict:
    ticket = db.get_ticket(ticket_id)
    now = datetime.now()
    deadline = datetime.fromisoformat(ticket["sla_deadline"])

    # Check if user reports the automated fix failed or asks for human
    escalate_requested = any(w in user_message.lower() for w in ["still not working", "didn't work", "failed", "human", "escalate", "engineer"])

    if now > deadline:
        reason = f"SLA Escalation Window Expired ({deadline.strftime('%H:%M:%S')})."
        packet = generate_handoff_packet(ticket, telemetry, reason)
        db.escalate_ticket(ticket_id, packet)
        return {"status": "ESCALATED", "reply": f"🚨 **SLA Escalation Window Breached.** Ticket **#{ticket_id}** and all execution logs have been routed to a Tier-2 Engineer.", "exec_log": None}

    if ticket["attempt_count"] >= ticket["max_attempts"] or (ticket["attempt_count"] >= 1 and escalate_requested):
        reason = f"Automated Tier-1 remediation did not resolve issue after {ticket['attempt_count']} attempt(s)."
        packet = generate_handoff_packet(ticket, telemetry, reason)
        db.escalate_ticket(ticket_id, packet)
        return {"status": "ESCALATED", "reply": f"🚨 **Escalating to Tier-2 Support (Ticket #{ticket_id}).** Since automated Tier-1 remediation did not resolve the problem, I have packaged my diagnostic logs and assigned a Tier-2 engineer.", "exec_log": None}

    # Select autonomous remediation tool
    tool_prompt = f"""
    You are an Autonomous Tier-1 IT Agent that EXECUTES fixes directly instead of asking users to do manual work.
    Select the best remediation tool for this issue:
    - fix_network_and_dns(host="8.8.8.8") -> Wi-Fi, internet, DNS, or connectivity drops
    - fix_print_spooler() -> Printer stuck, offline, or queue frozen
    - remediate_app_freeze(app_name) -> Teams, Outlook, Chrome, SAP, or VPN crashing/hanging
    - unlock_ad_account(username) -> Locked out, password expired, login failure
    - NONE -> Only if no automated tool applies

    Return ONLY valid JSON: {{"tool": "tool_name_or_NONE", "arg": "arg_value_or_empty"}}
    User: {ticket['user_name']} | Issue: "{user_message}"
    """
    decision = json.loads(client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": tool_prompt}],
        response_format={"type": "json_object"},
        temperature=0.0,
    ).choices[0].message.content)

    tool_name = decision.get("tool", "NONE")
    tool_arg = decision.get("arg", "") or ticket["user_name"]
    exec_log = ""

    if tool_name in TOOL_MAP:
        func = TOOL_MAP[tool_name]
        exec_log = func() if tool_name == "fix_print_spooler" else func(tool_arg if tool_name != "fix_network_and_dns" else "8.8.8.8")
        db.update_ticket_attempt(ticket_id, f"Attempt {ticket['attempt_count']+1} [{tool_name}]:\n{exec_log}")
    else:
        db.update_ticket_attempt(ticket_id, f"Attempt {ticket['attempt_count']+1}: Policy/SOP check executed.")

    updated = db.get_ticket(ticket_id)

    system_msg = f"""
    You are an Autonomous Tier-1 IT Execution Agent on endpoint {telemetry['hostname']}.
    CRITICAL RULE: Do NOT tell the employee to open settings, run commands, or fix things manually. YOU already executed the backend remediation tool below.
    Tool Execution Log:
    {exec_log if exec_log else 'No automated script matched.'}

    Report clearly in 2-3 bullet points:
    1. What automated fix you just executed on their machine/account.
    2. The verification result.
    3. Ask them to confirm if everything is working now (or click 'Still Not Working' to escalate to Tier-2).
    """
    messages = [{"role": "system", "content": system_msg}] + chat_history[-4:] + [{"role": "user", "content": user_message}]
    reply = client.chat.completions.create(model=MODEL_ID, messages=messages, temperature=0.2).choices[0].message.content

    return {"status": "OPEN", "reply": reply, "exec_log": exec_log}