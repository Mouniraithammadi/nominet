# catch_domain.py

import json
import time
import socket
import ssl
import threading
from datetime import datetime, timedelta

# EPP server configuration (per Nominet docs:contentReference[oaicite:6]{index=6}:contentReference[oaicite:7]{index=7})
EPP_HOST = "epp.nominet.org.uk"
EPP_PORT = 700
EPP_USER = "EXTRA"           # replace with your Nominet registrar tag
EPP_PASSWORD = "  "  # replace with your EPP login password
pass2 ="zetqM259N&4n7#"
# How many parallel registration attempts per domain
THREAD_COUNT = 5  # tune this based on your resources



# Basic EPP login XML
def build_login(user, pw):
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<epp xmlns="urn:ietf:params:xml:ns:epp-1.0">
  <command>
    <login>
      <clID>{user}</clID>
      <pw>{pw}</pw>
      <options>
        <version>1.0</version>
        <lang>en</lang>
      </options>
      <services>
        <objURI>urn:ietf:params:xml:ns:domain-1.0</objURI>
      </services>
    </login>
    <clTRID>ABC-12345</clTRID>
  </command>
</epp>"""

def test_epp_login():
    context = ssl.create_default_context()
    with socket.create_connection((EPP_HOST, EPP_PORT)) as sock:
        with context.wrap_socket(sock, server_hostname=EPP_HOST) as ssock:
            # Receive greeting
            greeting_len = int.from_bytes(ssock.recv(4), 'big')
            greeting = ssock.recv(greeting_len).decode()
            print("Greeting:\n", greeting)

            # Send login
            xml = build_login(EPP_USER, EPP_PASSWORD).encode()
            ssock.send(len(xml).to_bytes(4, 'big') + xml)

            # Receive response
            resp_len = int.from_bytes(ssock.recv(4), 'big')
            response = ssock.recv(resp_len).decode()
            print("Login Response:\n", response)
def register_domain(domain_name):
    context = ssl.create_default_context(cafile="/etc/ssl/certs/ca-certificates.crt")
    context.minimum_version = ssl.TLSVersion.TLSv1_2  # require TLS 1.2+
    with socket.create_connection((EPP_HOST, EPP_PORT)) as sock, \
         context.wrap_socket(sock, server_hostname=EPP_HOST) as ssock:

        def send_xml(xml_str):
            data = xml_str.encode()
            ssock.send(len(data).to_bytes(4, 'big') + data)
            resp_len = int.from_bytes(ssock.recv(4), 'big')
            return ssock.recv(resp_len).decode()

        # 1. Receive server greeting
        greeting = send_xml('')  # sock already open, read greeting first?
        # (some libraries require custom read; adjust as needed)

        # 2. Login command with proper namespace
        login_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
        <epp xmlns="urn:ietf:params:xml:ns:epp-1.0">
          <command>
            <login>
              <clID>{EPP_USER}</clID><pw>{EPP_PASSWORD}</pw>
              <options><version>1.0</version><lang>en</lang></options>
              <svcs><objURI>urn:ietf:params:xml:ns:domain-1.0</objURI></svcs>
            </login>
            <clTRID>login-{int(time.time())}</clTRID>
          </command>
        </epp>"""
        resp = send_xml(login_xml)
        root = ET.fromstring(resp)
        code = root.find('.//result').get('code')
        if code != '1000':
            print(f"Login failed ({code}): {resp}")
            return

        # 3. Domain create: minimal, no nameservers, one-year period
        create_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
        <epp xmlns="urn:ietf:params:xml:ns:epp-1.0"
             xmlns:domain="urn:ietf:params:xml:ns:domain-1.0">
          <command>
            <create>
              <domain:name>{domain_name}</domain:name>
              <domain:period unit="y">1</domain:period>
            </domain:create>
          </create>
          <clTRID>create-{domain_name}-{int(time.time())}</clTRID>
        </epp>"""
        resp = send_xml(create_xml)
        root = ET.fromstring(resp)
        code = root.find('.//result').get('code')
        msg = root.find('.//msg').text
        print(f"[{datetime.utcnow()}] Create {domain_name}: {code} – {msg}")

        # 4. Logout and close session gracefully
        logout_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <epp xmlns="urn:ietf:params:xml:ns:epp-1.0">
          <command>
            <logout/>
            <clTRID>logout-{int(time.time())}</clTRID>
          </command>
        </epp>"""
        send_xml(logout_xml)

def register_domain2(domain_name):
    """
    Connect to Nominet's EPP over TLS and attempt to register the domain.
    For speed, we create the domain with no nameservers (see:contentReference[oaicite:8]{index=8}).
    In a real implementation, handle XML construction, SSL certificate, errors, etc.
    """
    try:
        # Establish TLS connection
        context = ssl.create_default_context()
        with socket.create_connection((EPP_HOST, EPP_PORT)) as sock:
            with context.wrap_socket(sock, server_hostname=EPP_HOST) as ssock:
                # Login (placeholder XML; actual format per Nominet EPP schema)
                login_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<epp xmlns="urn:ietf:params:xml:ns:epp-1.0">
  <command>
    <login>
      <clID>{EPP_USER}</clID>
      <pw>{EPP_PASSWORD}</pw>
      <options><version>1.0</version><lang>en</lang></options>
      <svcs><objURI>urn:ietf:params:xml:ns:domain-1.0</objURI></svcs>
    </login>
    <clTRID>login-{int(time.time())}</clTRID>
  </command>
</epp>"""
                ssock.send(login_xml.encode())
                ssock.recv(4096)  # read server response (not processed here)

                # Domain create XML (no nameservers for speed, per Nominet's guidance:contentReference[oaicite:9]{index=9})
                create_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<epp xmlns="urn:ietf:params:xml:ns:epp-1.0"
     xmlns:domain="urn:ietf:params:xml:ns:domain-1.0">
  <command>
    <create>
      <domain:create>
        <domain:name>{domain_name}</domain:name>
        <!-- no <domain:ns> specified -->
      </domain:create>
    </create>
    <clTRID>create-{domain_name}-{int(time.time())}</clTRID>
  </command>
</epp>"""
                ssock.send(create_xml.encode())
                response = ssock.recv(4096)  # read create response
                print(f"[{datetime.utcnow()}] Response for {domain_name}: {response}...")
    except Exception as e:
        print(f"Error registering {domain_name}: {e}")
from tqdm import tqdm

def catch_domain(domain_entry):
    domain_name = domain_entry["domain"]
    expiry_str = domain_entry["expiry"]
    drop_dt = datetime.fromisoformat(expiry_str.replace("Z", "+00:00"))
    push_dt = drop_dt - timedelta(seconds=60)
    now = datetime.now(tz=drop_dt.tzinfo)
    delay = (push_dt - now).total_seconds()

    if delay > 0:
        print(f"🕒 {domain_name} - Waiting {int(delay)} seconds to start catch attempts.")
        for _ in tqdm(range(int(delay)), desc=f"⏳ {domain_name}", ncols=70):
            time.sleep(1)
    else:
        print(f"⚠️ {domain_name} already passed, attempting now...")

    print(f"🚀 Starting catch for {domain_name}")
    threads = []
    for _ in range(THREAD_COUNT):
        t = threading.Thread(target=register_domain, args=(domain_name,))
        threads.append(t)
        t.start()
    for t in threads:
        t.join()

# def catch_domain(domain_entry):
#     """Wait until just before drop time, then try registering the domain in parallel threads."""
#     domain_name = domain_entry["domain"]
#     expiry_str = domain_entry["expiry"]
#     # Parse expiry timestamp (assumed ISO UTC string like "2025-07-23T07:30:11Z")
#     expiry_dt = datetime.fromisoformat(expiry_str.replace("Z", "+00:00"))
#     # Compute drop time = expiry + 95 days (per Nominet policy:contentReference[oaicite:10]{index=10})
#     # Always drop at 06:00 UK time on day + 95
#     drop_dt = expiry_dt 
#     push_dt = drop_dt - timedelta(seconds=60)  # start 1 minute early
    
#     # Sleep until the push start time
#     now = datetime.now(tz=drop_dt.tzinfo)

#     delay = (push_dt - now).total_seconds()
#     if delay > 0:
#         print(f"Waiting {delay:.1f}s until attempting {domain_name}")
#         time.sleep(delay)
#     else:
#         print(f"**Alert**: Drop time already passed for {domain_name}, attempting now")

#     print(f"Attempting registration for {domain_name} at {datetime.utcnow()} (drop was {drop_dt} UTC)")
#     # Launch multiple threads to increase success chances
#     threads = []
#     for i in range(THREAD_COUNT):
#         t = threading.Thread(target=register_domain, args=(domain_name,))
#         threads.append(t)
#         t.start()
#     for t in threads:
#         t.join()
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import threading
import os
import signal
import sys

class DomainFileHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.src_path.endswith("domains.json"):
            print("\n🔄 domains.json changed. Restarting domain watcher...\n")
            os.execv(__file__, ["python3"] + sys.argv)

def start_file_watcher():
    event_handler = DomainFileHandler()
    observer = Observer()
    observer.schedule(event_handler, ".", recursive=False)
    observer.start()
    return observer

def main():
    observer = start_file_watcher()
    try:
        with open("domains.json", "r") as f:
            domains_list = json.load(f)
    except FileNotFoundError:
        print("No domains.json found; exiting")
        return

    for entry in domains_list:
        t = threading.Thread(target=catch_domain, args=(entry,))
        t.start()

    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()
