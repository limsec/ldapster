```
█ ⇣⇣ █▀█▄ █▀█▄ █▀█▄ █▀█▄ █▀█▄ █▀█▄ █▀█▄
▒ ⇣⇣ ▒ ██ ▒ ██ ▒▄██ ▒▄▄▄   ▒█ ▒▄   ▒ ↯↯
▓▄██ ▓▄██ ▓▀██ ▓    ▄▄██   ▓█ ▓▄██ ▓ v0.1
ACTIVE DIRECTORY LDAP OBFUSCATION BYPASS TESTER
```
TLDR
----------------
Uses known obfuscation techniques on LDAP client operations in effort to evade in-transit plain-text detection.
Create a test-shadow user object in target AD and use a credential with write access to the description attribute. 

**AI disclosure**: This script was vibe coded working with the Proton Lumo model via chat sessions.

PROJECT OVERVIEW
----------------
**ĽDAPSTER** is an Active Directory LDAP obfuscation tool used to test bypassing
simple string based inspection and alerting.  
All obfuscation techniques are through known public methods.

FEATURES
--------
+ Simple method to test an LDAP inspection watcher.
+ Interactive (step-by-step) or automated modes.
+ Visual comparison of plain-text vs. obfuscated strings.
+ OID attribute obfuscation (description → 002.05.04.013)
+ TCPDUMP evidence files (sudo required).

REQUIREMENTS
------------
- ldap3 == 2.9.1 (required)
- ldapx (optional - fallback exists if unavailable)
- tcpdump (requires sudo/root privileges for packet capture)
- Python 3.x (required)
- Valid Active Directory domain credentials (required)
- Network access to domain controller on LDAP port 389 (yesmmkthx)
- Sufficient permissions to bind to LDAP directory (and write the attribute)

INSTALLATION
------------  
**Clone the repository:**
> git clone https://gitlab.com/cjpattywack/ldapster/ldapster.git  
> cd ldapster

**Install Python dependencies:**
> pip install -r requirements.txt

**Or manually:**
> pip install ldap3==2.9.1

Verify tcpdump availability: (not required)
> sudo tcpdump -i any -c 1 -w /dev/null 2>/dev/null && echo "tcpdump OK"

USAGE
-------
**Basic execution (interactive mode):**
> ./project_ldapster_stable4.py

**Automated execution (no pauses):**
> ./project_ldapster_stable4.py --auto

**Specify network interface:**
> ./project_ldapster_stable4.py --interface eth0

**Minimal output mode:**
> ./project_ldapster_stable4.py --minimal

**Combined options:**
> ./project_ldapster_stable4.py --auto --interface ens160

COMMAND-LINE OPTIONS
----------------------
-h, --help            Show help message and exit  
-a, --auto            Run automatically without pause points  
-i  INTERFACE          Specify network interface (e.g., eth0)  
-m, --minimal         Minimal output mode for scripting  

WORKFLOW PHASES
---------------

PHASE 1 - SUMMARY
Displays configuration context: target infrastructure, authentication
credentials, demo parameters, and operational methodology.

PHASE 2 - COMPARISON
Visual comparison of plain-text versus obfuscated filter strings and
attribute names (e.g., description ⇉ 002.05.04.013).

PHASE 3 - BASELINE
Executes plain-text LDAP operations (search and modify) while capturing
network traffic to evidence_pcap_baseline.pcap. This establishes the
control set for comparison.

PHASE 4 - OBFUSCATED
Executes OID-substituted LDAP operations while capturing traffic to
evidence_pcap_obfuscated.pcap. Demonstrates potential inspection bypass.

PHASE 5 - VALIDATION
Performs final verification by retrieving the test object attributes
to confirm marker string persistence after obfuscated modify operation.

ANALYZING EVIDENCE FILES
--------------------------

After execution, analyze captured PCAP files with tshark:

View LDAP packets only:  
tshark -r evidence_pcap_baseline.pcap -Y ldap

Follow TCP stream (requires sudo):  
sudo tshark -r evidence_pcap_baseline.pcap -Y ldap -T fields -e ldap.name -e ldap.boundName

Compare baseline vs obfuscated captures:  
tshark -r evidence_pcap_baseline.pcap -Y ldap | grep description  
tshark -r evidence_pcap_obfuscated.pcap -Y ldap | grep description

EXPECTED OUTPUT BEHAVIOR
---------------------------

Successful obfuscation demonstration:  
• Both searches return identical results (same user object).  
• Baseline PCAP shows plaintext attribute name "description".  
• Obfuscated PCAP may show OID "002.05.04.013" instead.  
• Final validation confirms marker string persists in directory.  
• Security inspection tools may detect one variant but not the other.

FAILURE CONDITIONS
------------------

The script will report failures for:  
• LDAP bind authentication errors.  
• Invalid filter syntax causing search failures.  
• Insufficient permissions for modify operations.  
• Missing tcpdump binary or insufficient capture permissions.  
• Empty or missing PCAP evidence files.

CONFIGURATION
-------------

Edit the following constants at the top of the script to customize:  
TARGET_DC_HOSTNAME = "DC03.datlab.org"   # Domain controller hostname  
LDAP_PORT = 389                           # Standard LDAP port  
DOMAIN = "DATLAB"                         # AD domain  
TEST_USER = "administrator"               # Test account username  
MARKER_STRING = "LOLCAKESAREGOOD4YOU"     # Detection marker  
TARGET_DN = "CN=test-shadow,CN=Users..."  # Target object distinguished name

SECURITY DISCLAIMER
--------------------

THIS TOOL IS FOR AUTHORIZED SECURITY TESTING AND EDUCATIONAL PURPOSES ONLY.  
• Use only in environments where you have explicit written authorization  
• Never deploy against production systems without proper change control  
• Ensure compliance with your organization's acceptable use policies  
• Store captured credentials and evidence files securely  
• Delete test objects (test-shadow) after completion  

REFERENCES AND CREDITS
-------------------------

- Research and development of MaLDAPtive Sabi and DBO.  
https://github.com/MaLDAPtive/Invoke-Maldaptive  
https://twitter.com/sabi_elezi  
https://twitter.com/danielhbohannon  
- Macmod development of ldapx  
https://github.com/Macmod/ldapx  
- j0hnZ3RA development of ldapx-py  
https://github.com/j0hnZ3RA/ldapx-py  
- LDAP OID Reference Guide  
https://ldap.com/ldap-oid-reference-guide/

Known attribute OID reference:  
• description = 2.5.4.13  
• sAMAccountName = 5.1.14.1.1

SUPPORT AND CONTRIBUTIONS
----------------------------
> email cjpattison@proton.me

Version History
---------------
v0.1 - Initial prototype release (stable4)

LICENSE
-------
MIT License

AUTHOR
------
cjpattywack  
Contact: cjpattison@proton.me  
Repository: https://gitlab.com/cjpattywack  

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
