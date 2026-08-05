#!/usr/bin/env python3
"""
PROJECT LDAPSTER prototype stable 4
TODO: early check for LDAP port accessibility.
TODO: github documentation.
TODO: credits and references.
TODO: warning sudo needed for tcpdump.
TODO: remove dependencies
"""

import sys
import os
import time
import argparse
import socket
import subprocess
import tempfile
import textwrap
import struct
from datetime import datetime
import shutil  # Add to imports at top of script

# --- Configuration (Preserved from Original) ---
TARGET_DC_HOSTNAME = "DC03.datlab.org"
LDAP_PORT = 389
TEST_USER = "administrator"
TEST_PASS = "Password123#"
DOMAIN = "DATLAB"
MARKER_STRING = "LOLCAKESAREGOOD4YOU"
INTERFACE = None
WRAP_WIDTH = 60
TARGET_DN = "CN=test-shadow,CN=Users,DC=datlab,DC=org"

# --- Resolve Target IP (Preserved) ---
try:
    TARGET_DC_IP = socket.gethostbyname(TARGET_DC_HOSTNAME)
except Exception as e:
    TARGET_DC_IP = None
    print(f"ERROR: Could not resolve {TARGET_DC_HOSTNAME}: {e}")
    sys.exit(1)

# --- ANSI Color Codes (Preserved) ---
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    CYAN = "\033[96m"
    DIM = "\033[2m"
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"

# --- Progress Tracker ---
PHASE_STATUS = {}

def init_phases():
    global PHASE_STATUS
    PHASE_STATUS = {
        'summary': ' ',
        'compare': ' ',
        'baseline': ' ',
        'obfuscate': ' ',
        'validate': ' ',
        'final': ' '
    }

def print_banner():
    m = PHASE_STATUS
    # Updated ASCII art with cleaner lines and wider tab spacing
    art = f"""{Colors.YELLOW}{Colors.BOLD}
█ ⇣⇣ █▀█▄ █▀█▄ █▀█▄ █▀█▄ █▀█▄ █▀█▄ █▀█▄
▒ ⇣⇣ ▒ ██ ▒ ██ ▒▄██ ▒▄▄▄   ▒█ ▒▄   ▒ ↯↯
▓▄██ ▓▄██ ▓▀██ ▓    ▄▄██   ▓█ ▓▄██ ▓ v0.1
AD LDAP OBFUSCATION BYPASS TESTER{Colors.RESET}
[{'▶' if m['summary']==' ' else ' '}] summary\t\t[{m['summary']}]
[{'▶' if m['compare']==' ' else ' '}] compare\t\t[{m['compare']}]
[{'▶' if m['baseline']==' ' else ' '}] baseline\t\t[{m['baseline']}]
[{'▶' if m['obfuscate']==' ' else ' '}] obfuscate\t\t[{m['obfuscate']}]
[{'▶' if m['validate']==' ' else ' '}] validate\t\t[{m['validate']}]
[{'▶' if m['final']==' ' else ' '}] final\t\t[{m['final']}]"""
    print(art)

def mark_phase(phase, success):
    PHASE_STATUS[phase] = '√' if success else '×'

def redraw_banner():
    # Clears screen and prints banner
    print("\033[2J\033[H", end="")
    print_banner()

def mark_phase(phase, success):
    PHASE_STATUS[phase] = '√' if success else '×'

def redraw_banner():
    print("\033[2J\033[H", end="")
    print_banner()

# --- Utility Functions (Preserved) ---

def print_section_header(title):
    print(f"{Colors.DIM}⇲⇲ {title.upper()}{Colors.RESET}")

def wait_for_continue(message="<< enter >>"):
    print(f"\n{Colors.DIM}{message}{Colors.RESET}")
    try:
        input()
    except EOFError:
        pass

def get_interface():
    try:
        result = subprocess.run(["ip", "route", "get", TARGET_DC_IP], capture_output=True, text=True, timeout=5)
        if "dev" in result.stdout:
            parts = result.stdout.split()
            return parts[parts.index("dev") + 1]
    except: pass
    return "eth0"

# --- Core Logic Functions (PRESERVED VERBATIM) ---

def execute_ldap_query(filter_str, dc_ip):
    """Executes an LDAP search using ldap3."""
    try:
        from ldap3 import Server, Connection, NTLM, SUBTREE
        server = Server(dc_ip, port=LDAP_PORT, connect_timeout=5, get_info=None)
        conn_user = f"{DOMAIN}\\{TEST_USER}"
        conn = Connection(server, user=conn_user, password=TEST_PASS, authentication=NTLM, auto_bind=False)
        
        if not conn.bind():
            return False, f"Bind failed: {conn.result.get('description')}", []
        
        success = conn.search(
            search_base="DC=datlab,DC=org",
            search_filter=filter_str,
            search_scope=SUBTREE,
            attributes=["cn", "sAMAccountName", "description"],
            size_limit=50
        )
        
        result_desc = conn.result.get('description', 'OK')
        result_code = conn.result.get('result', 0)
        entries_count = len(conn.entries)
        
        conn.unbind()
        
        msg = f"Code: {result_code}, Desc: {result_desc}, Entries: {entries_count}"
        return success, msg, list(conn.entries)
        
    except Exception as e:
        return False, str(e), []

def execute_ldap_modify(dn, attr_name, marker_val, dc_ip):
    """Executes an LDAP modify using ldap3."""
    try:
        from ldap3 import Server, Connection, NTLM, MODIFY_REPLACE, ALL
        server = Server(dc_ip, port=LDAP_PORT, connect_timeout=5, get_info=ALL)
        conn_user = f"{DOMAIN}\\{TEST_USER}"
        conn = Connection(server, user=conn_user, password=TEST_PASS, authentication=NTLM, auto_bind=False, check_names=False)
        
        if not conn.bind():
            return False, f"Bind failed: {conn.result.get('description')}", None
        
        result = conn.modify(dn, {attr_name: [(MODIFY_REPLACE, [marker_val])]})
        
        if result:
            conn.search(dn, "(objectClass=*)", attributes=["description"])
            if conn.entries:
                current_val = str(conn.entries[0].description.value)
                conn.unbind()
                return True, f"Success. Verified: '{current_val}'", current_val
            else:
                conn.unbind()
                return True, "Success (verify skipped)", None
        else:
            err_desc = conn.result.get('description', 'Unknown error')
            conn.unbind()
            return False, f"Modify failed: {err_desc}", None
            
    except Exception as e:
        return False, f"Exception: {str(e)}", None

def print_entries(entries):
    """Prints LDAP entries in a table."""
    if not entries:
        print("  No entries returned.")
        print(f"{Colors.CYAN}[ COMPARISON ]{Colors.RESET}")
        return
    
    print(f"  Found {len(entries)} entries:")
    print(f"  {'Username':<20} | {'CN':<25} | {'Description':<30}")
    print(f"  {'-' * 20} | {'-' * 25} | {'-' * 30}")
    
    for entry in entries:
        try:
            username = str(entry.sAMAccountName) if hasattr(entry, 'sAMAccountName') else "N/A"
            cn = str(entry.cn) if hasattr(entry, 'cn') else "N/A"
            desc = str(entry.description) if hasattr(entry, 'description') else "(empty)"
            
            if len(desc) > 28: desc = desc[:25] + "..."
            if len(username) > 18: username = username[:15] + "..."
            if len(cn) > 23: cn = cn[:20] + "..."
            
            print(f"  {username:<20} | {cn:<25} | {desc:<30}")
        except Exception:
            print(f"  [Error parsing entry]")

# --- Phase Implementations ---

def step_1_summary(minimal=False):
    """Phase 1: Display Configuration Variables."""
    iface = INTERFACE or get_interface()
    
    if minimal:
        print(f"\n{Colors.CYAN}{Colors.BOLD}[SUMMARY AND CONTEXT]{Colors.RESET}")
        print(f"  LDAP server:  {TARGET_DC_HOSTNAME} ({TARGET_DC_IP})")
        print(f"  Credential:   {DOMAIN}\\{TEST_USER}")
        print(f"  Interface:    {iface}")
        return True
    print(f"\n{Colors.CYAN}{Colors.BOLD}[SUMMARY AND CONTEXT]{Colors.RESET}")
    #print_section_header("Summary: Configuration & Context")
    print(f"\n{Colors.CYAN}[TARGET INFRASTRUCTURE]{Colors.RESET}")
    print(f"  Hostname      : {TARGET_DC_HOSTNAME}")
    print(f"  Resolved IP   : {TARGET_DC_IP}")
    print(f"  Port          : {LDAP_PORT}")
    print(f"  Interface     : {iface}")

    print(f"\n{Colors.CYAN}[AUTHENTICATION]{Colors.RESET}")
    print(f"  Domain        : {DOMAIN}")
    print(f"  User          : {TEST_USER}")
    print(f"  Password      : {'*' * len(TEST_PASS)}")

    print(f"\n{Colors.CYAN}[DEMO PARAMETERS]{Colors.RESET}")
    print(f"  Target DN     : {TARGET_DN}")
    print(f"  Marker String : {MARKER_STRING}")
    print(f"  Attribute     : description (OID: 2.5.4.13)")

    print(f"\n{Colors.CYAN}[OPERATIONAL CONTEXT]{Colors.RESET}")
    print(f"  Libraries     : ldap3 (Transport), ldapx (Obfuscation)")
    print(f"  Operations    : SEARCH (Read), MODIFY (Write)")
    print(f"  Variants      : Plaintext vs. Obfuscated (OID Substitution)")
    print(f"  Evidence      : tcpdump capture to .pcap file")
    
    print(f"\n{Colors.BOLD}Ready to proceed to Compare phase...{Colors.RESET}")
    return True

def step_2_compare(minimal=False):
    """Phase 2: Visual comparison of strings."""
    orig_filter = "(&(sAMAccountName=test-shadow)(description=*))"
    attr_name_plain = "description"
    attr_name_obf = "002.05.04.013"
    
    obf_filter = None
    try:
        import ldapx
        opts = ldapx.Options()
        opts.set('FiltOIDIncludePrefix', False)
        obf_filter = ldapx.obfuscate_filter(orig_filter, "O", options=opts).strip()
    except ImportError:
        obf_filter = "(&(sAMAccountName=test-shadow)(02.005.004.013=*))"
    except Exception:
        obf_filter = "(&(sAMAccountName=test-shadow)(02.005.004.013=*))"

    if minimal:
        print(f"\n{Colors.CYAN}{Colors.BOLD}[COMPARISON]{Colors.RESET}")
        print(f"  Plaintext:    {orig_filter}")
        print(f"  Obfuscated:   {obf_filter}")
        print(f"  Attribute:    {attr_name_plain} ⇉ {attr_name_obf}")
        return True
    
    #print_section_header("Compare: Plaintext vs. Obfuscated Strings")
    print(f"\n{Colors.CYAN}{Colors.BOLD}[COMPARISON DISPLAY]{Colors.RESET}")
    
    width = max(len(orig_filter), len(obf_filter)) + 4
    
    #print(f"\n{Colors.CYAN}[ FILTER STRINGS ]{Colors.RESET}")
    #print(f"{'PLAINTEXT':^{width}} | {'OBFUSCATED':^{width}}")
    #print(f"{'-' * width} | {'-' * width}")
    print(f"\n{Colors.CYAN}[COMPARISON]{Colors.RESET}")
    print(f"  Plaintext:    {orig_filter}")
    print(f"  Obfuscated:   {obf_filter}")
    print(f"  Attribute:    {attr_name_plain} ⇉ {attr_name_obf}")
    #print(f"{orig_filter:^{width}} | {obf_filter:^{width}}")
    
    print(f"\n{Colors.CYAN}[ATTRIBUTE NAMES]{Colors.RESET}")
    print(f"{'  PLAINTEXT':<20}..|{'OBFUSCATED':<20}")
    #print(f"{'-' * 20} | {'-' * 20}")
    print(f"  {attr_name_plain:<20}|{attr_name_obf:<20}")
    
    print(f"\nNote: The obfuscated version uses the {Colors.BOLD}OID (002.05.04.013){Colors.RESET} instead of the attribute name.")
    print(f"This bypasses inspection tools looking for 'description'.{Colors.RESET}")
    return True

def step_3_baseline(minimal=False):
    """Phase 3: Start tcpdump, run plaintext ops, validate, stop capture."""
    iface = INTERFACE or get_interface()
    plain_filter = "(&(sAMAccountName=test-shadow)(description=*))"
    plain_marker = "PLAIN_MODIFY_MARKER"
    pcap_file = tempfile.mktemp(suffix="_baseline.pcap")
    
    if minimal:
        print(f"\n{Colors.CYAN}{Colors.BOLD}[PLAINTEXT SEARCH/MODIFY]{Colors.RESET}")
        print(f"  tcpdump: ⇉ {os.path.basename(pcap_file)}")
    
    if not minimal:
        #print_section_header("Baseline: Plaintext Operations")
        print(f"\n{Colors.CYAN}{Colors.BOLD}[BASELINE | PLAINTEXT | LDAP]{Colors.RESET}")
        print(f"   Interface: {iface}")
        print(f"   Target IP: {TARGET_DC_IP}")
        print(f"   {Colors.CYAN}Starting tcpdump on {iface}...{Colors.RESET}")
        print(f"   Evidence file: {pcap_file}")
    
    cmd = ["tcpdump", "-i", iface, "-w", pcap_file, "-U", f"host {TARGET_DC_IP} and port {LDAP_PORT}", "-c", "100"]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(1)
    
    all_ok = True
    
    if not minimal:
        #print("\n>> Executing Plaintext Operations...")
        #print(f"\n{Colors.CYAN}[]{Colors.RESET}")
        print(f"\n  [{Colors.BOLD}PHASE 3A: SEARCH (READ){Colors.RESET}]")
        print(f"   Filter: {plain_filter}")
        print("   Sending PLAINTEXT Search...")
    else:
        print(f"  searchOp:", end="", flush=True)
    
    success, msg, entries = execute_ldap_query(plain_filter, TARGET_DC_IP)
    
    if not minimal:
        print(f"   Result: {msg}\n")
        if success:
            print_entries(entries)
        else:
            print(f"{Colors.RED}Search Failed: {msg}{Colors.RESET}")
    else:
        print(f" {'OK' if success else 'FAIL'}")
        if not success:
            all_ok = False
    
    time.sleep(0.5)
    
    if not minimal:
        print(f"\n  [{Colors.BOLD}PHASE 3B: MODIFY (WRITE){Colors.RESET}]")
        print(f"   Attr: description")
        print(f"   Val: {plain_marker}")
        print("   Sending PLAINTEXT Modify...")
    else:
        print(f"  modifyOp:", end="", flush=True)
    
    success, msg, val = execute_ldap_modify(TARGET_DN, "description", plain_marker, TARGET_DC_IP)
    
    if not minimal:
        print(f"   Result: {msg}")
        if success:
            print(f"\n{Colors.GREEN}[VALIDATION] Modify confirmed. Current value: '{val}'{Colors.RESET}")
        else:
            print(f"\n{Colors.RED}[VALIDATION FAILED] {msg}{Colors.RESET}")
    else:
        print(f" {'OK' if success else 'FAIL'}")
        if not success:
            all_ok = False
    
    time.sleep(1)
    
    if not minimal:
        print(f"{Colors.CYAN}Stopping tcpdump capture...{Colors.RESET}")
    
    if proc.poll() is None:
        proc.terminate()
        try: 
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    
    if os.path.exists(pcap_file) and os.path.getsize(pcap_file) > 0:
        if not minimal:
            print(f"\n{Colors.GREEN}[SUCCESS]{Colors.RESET} Baseline capture complete.")
            print(f"{Colors.CYAN}Evidence File: {pcap_file}{Colors.RESET}")
            print(f"{Colors.YELLOW}Current file contains ONLY plaintext operations.{Colors.RESET}")
        else:
            print(f"  Evidence: {os.path.basename(pcap_file)}")
    else:
        if not minimal:
            print(f"\n{Colors.RED}[WARNING]{Colors.RESET} Capture file is empty or missing.")
            print("Ensure you have permissions to capture on the interface.")
        else:
            print(f"  {Colors.RED}Capture failed!{Colors.RESET}")
        all_ok = False
    
    return all_ok

def step_4_obfuscated(minimal=False):
    """Phase 4: Run obfuscated ops, capture to new file, stop capture."""
    iface = INTERFACE or get_interface()
    orig_filter = "(&(sAMAccountName=test-shadow)(description=*))"
    obf_filter = None
    
    try:
        import ldapx
        opts = ldapx.Options()
        opts.set('FiltOIDIncludePrefix', False)
        obf_filter = ldapx.obfuscate_filter(orig_filter, "O", options=opts).strip()
    except ImportError:
        obf_filter = "(&(sAMAccountName=test-shadow)(02.005.004.013=*))"
    except Exception:
        obf_filter = "(&(sAMAccountName=test-shadow)(02.005.004.013=*))"

    obf_attr = "002.05.04.013"
    obf_marker = "OBFUSCATED_TEST_MARKER"
    pcap_file = tempfile.mktemp(suffix="_obfuscated.pcap")
    
    if minimal:
        print(f"\n{Colors.CYAN}{Colors.BOLD}[OBFUSCATED SEARCH/MODIFY]{Colors.RESET}")
        print(f"  tcpdump: ⇉ {os.path.basename(pcap_file)}")
        
    if not minimal:
        #print_section_header("Obfuscated: OID Substitution Operations")
        print(f"\n{Colors.CYAN}{Colors.BOLD}[OBFUSCATiON | BYPASS ATTEMPT | LDAP]{Colors.RESET}")
        print(f"   Interface: {iface}")
        print(f"   Target IP: {TARGET_DC_IP}")
        print(f"   {Colors.CYAN}Starting tcpdump on {iface}...{Colors.RESET}")
        print(f"   Evidence file: {pcap_file}")
    
    cmd = ["tcpdump", "-i", iface, "-w", pcap_file, "-U", f"host {TARGET_DC_IP} and port {LDAP_PORT}", "-c", "100"]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(1)
    
    all_ok = True
    
    if not minimal:
        #print("\n>>> Executing Obfuscated Operations...")
        print(f"\n  [{Colors.BOLD}PHASE 4A: SEARCH (READ){Colors.RESET}]")
        print(f"   Filter: {obf_filter}")
        print("   Sending OBFUSCATED Search...")
    else:
        print(f"  searchOp:", end="", flush=True)
    
    success, msg, entries = execute_ldap_query(obf_filter, TARGET_DC_IP)
    
    if not minimal:
        print(f"   Result: {msg}\n")
        if success:
            print_entries(entries)
        else:
            print(f"{Colors.RED}Search Failed: {msg}{Colors.RESET}")
    else:
        print(f" {'OK' if success else 'FAIL'}")
        if not success:
            all_ok = False
    
    time.sleep(0.5)
    
    if not minimal:
        print(f"\n  [{Colors.BOLD}PHASE 4B: MODIFY (WRITE){Colors.RESET}]")
        print(f"   Attr: {obf_attr} (OID)")
        print(f"   Val: {obf_marker}")
        print("   Sending OBFUSCATED Modify...")
    else:
        print(f"  modifyOp:", end="", flush=True)
    
    success, msg, val = execute_ldap_modify(TARGET_DN, obf_attr, obf_marker, TARGET_DC_IP)
    
    if not minimal:
        print(f"   Result: {msg}")
        if success:
            print(f"{Colors.GREEN}\n[VALIDATION] Modify confirmed. Current value: '{val}'{Colors.RESET}")
        else:
            print(f"{Colors.RED}[VALIDATION FAILED] {msg}{Colors.RESET}")
    else:
        print(f" {'OK' if success else 'FAIL'}")
        if not success:
            all_ok = False
    
    time.sleep(1)
    
    if not minimal:
        print(f"{Colors.CYAN}Stopping tcpdump capture...{Colors.RESET}")
    
    if proc.poll() is None:
        proc.terminate()
        try: 
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    
    if os.path.exists(pcap_file) and os.path.getsize(pcap_file) > 0:
        if not minimal:
            print(f"\n{Colors.GREEN}[SUCCESS]{Colors.RESET} Obfuscated capture complete.")
            print(f"{Colors.CYAN}Evidence File: {pcap_file}{Colors.RESET}")
            print(f"\n{Colors.DIM}--- Evidence Summary ---{Colors.RESET}")
            print(f"  Baseline File:   {tempfile.mktemp(suffix='_baseline.pcap')} (from Step 3)")
            print(f"  Obfuscated File: {pcap_file}")
            print(f"{Colors.DIM}Use 'tshark -r <file> -Y ldap' to analyze.{Colors.RESET}")
        else:
            print(f"  Evidence: {os.path.basename(pcap_file)}")
    else:
        if not minimal:
            print(f"\n{Colors.RED}[WARNING]{Colors.RESET} Capture file is empty or missing.")
            print("Ensure you have permissions to capture on the interface.")
        else:
            print(f"  {Colors.RED}Capture failed!{Colors.RESET}")
        all_ok = False
    
    return all_ok

def step_5_validation(minimal=False):
    """Phase 5: Final verification - Retrieve test account attributes."""
    final_filter = f"(cn=test-shadow)"
    
    if not minimal:
        print(f"\n{Colors.CYAN}{Colors.BOLD}[OBFUSCATED MODIFY VERIFY]{Colors.RESET}")
        print(f"\n{Colors.CYAN}[VERIFY]{Colors.RESET}")
        print(f"  {Colors.CYAN}Performing final read to confirm marker persistence...{Colors.RESET}")
        print(f"  Target: {TARGET_DN}")
        print(f"  Filter: {final_filter}")
        print("  Executing final search...")
    else:
        print(f"\n{Colors.CYAN}{Colors.BOLD}[FINAL OBFUSCATED MODIFY CHECK]{Colors.RESET}")
        print(f"  FINAL READ...     ", end="", flush=True)
    
    success, msg, entries = execute_ldap_query(final_filter, TARGET_DC_IP)
    
    if not success:
        if not minimal:
            print(f"{Colors.RED}[FAILED] Could not retrieve user: {msg}{Colors.RESET}")
        else:
            print(f" FAIL")
        return False
    
    if not entries:
        if not minimal:
            print(f"{Colors.YELLOW}[WARNING] No entries found matching 'cn=test-shadow'.{Colors.RESET}")
        else:
            print(f" FAIL (no entries)")
        return False
    
    entry = entries[0]
    
    try:
        cn_val = str(entry.cn.value) if hasattr(entry, 'cn') and hasattr(entry.cn, 'value') else "N/A"
        sam_val = str(entry.sAMAccountName.value) if hasattr(entry, 'sAMAccountName') and hasattr(entry.sAMAccountName, 'value') else "N/A"
        desc_val = str(entry.description.value) if hasattr(entry, 'description') and hasattr(entry.description, 'value') else "(empty)"
        
        if len(desc_val) > 40:
            desc_val = desc_val[:37] + "..."
        
        if not minimal:
            print(f"\n{Colors.GREEN}[SUCCESS] User Retrieved:{Colors.RESET}")
            print(f"  {Colors.BOLD}CN:{Colors.RESET}                {cn_val}")
            print(f"  {Colors.BOLD}sAMAccountName:{Colors.RESET}    {sam_val}")
            print(f"  {Colors.BOLD}Description:{Colors.RESET}       {desc_val}")
            
            if "PLAIN_MODIFY_MARKER" in desc_val:
                print(f"\n{Colors.GREEN}[CHECK] Plaintext marker detected.{Colors.RESET}")
            if "OBFUSCATED_TEST_MARKER" in desc_val:
                print(f"{Colors.GREEN}[CHECK] Obfuscated marker detected.{Colors.RESET}")
                
            if "PLAIN_MODIFY_MARKER" not in desc_val and "OBFUSCATED_TEST_MARKER" not in desc_val:
                print(f"\n{Colors.YELLOW}[NOTE] Neither expected marker found in description.{Colors.RESET}")
        else:
            print(f" OK")
            print(f"  CN:               {cn_val}")
            print(f"  sAMAccountName:   {sam_val}")
            print(f"  Description:      {desc_val}")
        
    except Exception as e:
        if not minimal:
            print(f"{Colors.RED}[ERROR] Failed to parse entry attributes: {e}{Colors.RESET}")
            print(f"Raw Entry: {entry}")
        else:
            print(f" FAIL (parse error)")
        return False
    
    if not minimal:
        print(f"\n{Colors.DIM}Workflow complete. Review evidence files from Steps 3 & 4.{Colors.RESET}")
    
    return True

def main():
    parser = argparse.ArgumentParser(description="LDAP Purple Team Demo - v2.0 Workflow")
    parser.add_argument("--auto", "-a", action="store_true", help="Run automatically without pauses")
    parser.add_argument("--interface", "-i", help="Network interface (e.g., eth0)")
    parser.add_argument("--minimal", "-m", action="store_true", help="Minimal output mode")
    args = parser.parse_args()

    global INTERFACE
    INTERFACE = args.interface

    init_phases()
    
    # FIX: Use redraw_banner() for the initial display to clear screen first
    # Remove any standalone print_banner() calls before this
    redraw_banner()
    
    # --- Phase 1: Summary ---
    ok = step_1_summary(minimal=args.minimal)
    mark_phase('summary', ok)
    
    if not args.auto: wait_for_continue()
    else: time.sleep(2)
    
    # --- Phase 2: Compare ---
    redraw_banner()
    ok = step_2_compare(minimal=args.minimal)
    mark_phase('compare', ok)
    
    if not args.auto: wait_for_continue()
    else: time.sleep(2)
    
    # --- Phase 3: Baseline ---
    redraw_banner()
    ok = step_3_baseline(minimal=args.minimal)
    mark_phase('baseline', ok)
    
    if not args.auto: wait_for_continue()
    else: time.sleep(2)
    
    # --- Phase 4: Obfuscated ---
    redraw_banner()
    ok = step_4_obfuscated(minimal=args.minimal)
    mark_phase('obfuscate', ok)
    
    if not args.auto: wait_for_continue()
    else: time.sleep(2)
    
    # --- Phase 5: Validation ---
    redraw_banner()
    ok = step_5_validation(minimal=args.minimal)
    mark_phase('validate', ok)
    mark_phase('final', ok)
    
    if not args.auto: wait_for_continue()
    else: time.sleep(2)
    
    # Final banner redraw
    redraw_banner()
    
    #print(f"{Colors.DIM}<< complete >>{Colors.RESET}\n")
    
    print(f"""{Colors.YELLOW}{Colors.BOLD}         ┓     
⠏┏┏┓┏┳┓┏┓┃┏┓╋┏┓
 ┗┗┛┛┗┗┣┛┗┗ ┗┗ ⇲
       ┛       \n""")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.RED}Interrupted by user.{Colors.RESET}")
        sys.exit(0)
