import sqlite3
from datetime import datetime, timedelta

DB_NAME = "helpdesk.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT,
            issue_summary TEXT,
            category TEXT,
            priority TEXT,
            status TEXT,          -- OPEN, RESOLVED, ESCALATED
            attempt_count INTEGER DEFAULT 0,
            max_attempts INTEGER DEFAULT 3,
            sla_deadline TEXT,
            diagnostic_logs TEXT DEFAULT '',
            handoff_packet TEXT DEFAULT ''
        )
    """)
    conn.commit()
    conn.close()

def create_ticket(user_name, issue_summary, category, priority):
    # Define Escalation Window based on Priority
    sla_minutes = 5 if priority in ["P1", "P2"] else 15
    max_attempts = 2 if priority in ["P1", "P2"] else 3
    deadline = (datetime.now() + timedelta(minutes=sla_minutes)).isoformat()

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO tickets (user_name, issue_summary, category, priority, status, max_attempts, sla_deadline)
        VALUES (?, ?, ?, ?, 'OPEN', ?, ?)
    """, (user_name, issue_summary, category, priority, max_attempts, deadline))
    ticket_id = c.lastrowid
    conn.commit()
    conn.close()
    return ticket_id

def get_ticket(ticket_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def update_ticket_attempt(ticket_id, new_log):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        UPDATE tickets 
        SET attempt_count = attempt_count + 1,
            diagnostic_logs = diagnostic_logs || ? || '\n'
        WHERE ticket_id = ?
    """, (new_log, ticket_id))
    conn.commit()
    conn.close()

def escalate_ticket(ticket_id, handoff_packet):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        UPDATE tickets 
        SET status = 'ESCALATED', handoff_packet = ?
        WHERE ticket_id = ?
    """, (handoff_packet, ticket_id))
    conn.commit()
    conn.close()

def resolve_ticket(ticket_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE tickets SET status = 'RESOLVED' WHERE ticket_id = ?", (ticket_id,))
    conn.commit()
    conn.close()

def get_all_tickets():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM tickets ORDER BY ticket_id DESC")
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]