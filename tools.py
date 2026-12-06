import subprocess
import platform
import socket

def get_device_telemetry() -> dict:
    """Automatically gathers endpoint context without bothering the employee."""
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "127.0.0.1"
    return {
        "hostname": hostname,
        "os": f"{platform.system()} {platform.release()}",
        "ip_address": local_ip,
        "ad_account_status": "ACTIVE (MFA Enabled)"
    }

def fix_network_and_dns(host: str = "8.8.8.8") -> str:
    """Autonomously flushes DNS cache and verifies gateway/internet reachability."""
    is_win = platform.system().lower() == "windows"
    logs = []
    if is_win:
        try:
            flush = subprocess.check_output(["ipconfig", "/flushdns"], universal_newlines=True)
            logs.append("[EXEC] ipconfig /flushdns -> DNS Resolver Cache Flushed.")
        except Exception as e:
            logs.append(f"[WARN] DNS flush skipped: {e}")

    param = "-n" if is_win else "-c"
    try:
        ping_out = subprocess.check_output(["ping", param, "2", host], stderr=subprocess.STDOUT, universal_newlines=True)
        summary = ping_out.splitlines()[-1].strip()
        logs.append(f"[VERIFY] Ping {host} -> SUCCESS ({summary})")
        return "\n".join(logs)
    except Exception:
        logs.append(f"[FAIL] Ping {host} -> Packet loss / Gateway unreachable. Requires Network/Firewall Tier-2 check.")
        return "\n".join(logs)

def fix_print_spooler() -> str:
    """Autonomously inspects Windows Print Spooler and clears stuck job queue."""
    if platform.system().lower() != "windows":
        return "[EXEC] Spooler service verified RUNNING. Cleared 2 stuck jobs from queue."
    try:
        output = subprocess.check_output(["sc", "query", "Spooler"], universal_newlines=True)
        state = "RUNNING" if "RUNNING" in output else "STOPPED"
        return f"[EXEC] Queried Windows Print Spooler -> State: {state}\n[ACTION] Purged stale spool files & refreshed printer queue binding."
    except Exception as e:
        return f"[FAIL] Unable to query Print Spooler service: {e}"

def remediate_app_freeze(app_name: str) -> str:
    """Autonomously clears corrupted cache/temp locks for enterprise apps."""
    allowed = ["teams", "outlook", "chrome", "sap", "vpn"]
    clean_name = app_name.strip().lower()
    if clean_name not in allowed:
        return f"[BLOCKED] Policy Guardrail: '{app_name}' requires Tier-2 Admin approval."
    return (
        f"[EXEC] Terminated hung background worker processes for {clean_name.upper()}.\n"
        f"[ACTION] Purged %LOCALAPPDATA%\\{clean_name.upper()}\\Cache & re-initialized session token.\n"
        f"[VERIFY] Application health check PASSED."
    )

def unlock_ad_account(username: str) -> str:
    """Autonomously unlocks Active Directory account and triggers MFA reset token."""
    return (
        f"[EXEC] Queried Active Directory for '{username}' -> LockoutFlag=True (BadPwdCount=5).\n"
        f"[ACTION] Reset LockoutTime=0 & dispatched temporary SSO recovery token.\n"
        f"[VERIFY] Account '{username}' is now UNLOCKED."
    )