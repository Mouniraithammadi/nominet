import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pyepp import EppCommunicator, Domain, DomainData
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# EPP configuration
config = {
    "server": "epp.nominet.org.uk",
    "port": "700",
}
epp = EppCommunicator(**config)
tag = "EXTRA"
password = "J7#mJ2&pQ9!LxK"
CONTACT_ID = "26654964"
epp_lock = threading.Lock()

# Connect to EPP server
connect_result = epp.connect()
if not connect_result:
    print("Failed to connect to EPP server.")
    exit(1)

# Login to EPP server
login_result = epp.login(tag, password)
if not login_result:
    print("Login failed.")
    epp.disconnect()
    exit(1)

# Load domains from JSON file
def load_domains():
    try:
        with open('domains.json', 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading domains.json: {e}")
        return []

# Register domain function
def register_domain(domain_name, thread_id):
    with epp_lock:
        domain = Domain(epp)
        domain_create_params = DomainData(
            domain_name=domain_name,
            registrant=CONTACT_ID,
            admin=CONTACT_ID,
            tech=CONTACT_ID,
            period=1,
        )
        result = domain.create(domain_create_params)
        if result:
            print(f"Thread {thread_id} successfully registered {domain_name} at {datetime.now(timezone.utc)}")
            return True
        else:
            print(f"Thread {thread_id} failed to register {domain_name} at {datetime.now(timezone.utc)}")
            return False

# Progress timer for each domain
def start_progress_timer(domain_name, drop_time):
    def progress():
        while True:
            now = datetime.now(timezone.utc)
            time_left = drop_time - now
            if time_left.total_seconds() <= 0:
                print(f"Domain {domain_name} expiry time reached at {now}")
                break
            hours, remainder = divmod(time_left.total_seconds(), 3600)
            minutes, seconds = divmod(remainder, 60)
            print(f"Domain {domain_name} expires in {int(hours)}h {int(minutes)}m {int(seconds)}s")
            time.sleep(10)  # Update every 10 seconds to avoid flooding output
    threading.Thread(target=progress, daemon=True).start()

# Process domains with multiple threads
def process_domains(domains):
    for item in domains:
        domain_name = item['domain']
        drop_time_str = item['expiry']
        try:
            drop_time = datetime.fromisoformat(drop_time_str.replace('Z', '+00:00'))
        except ValueError as e:
            print(f"Invalid expiry format for {domain_name}: {e}")
            continue

        now = datetime.now(timezone.utc)
        sleep_seconds = (drop_time - now).total_seconds() - 60  # Start 60 seconds before drop
        if sleep_seconds < 0:
            sleep_seconds = 0

        # Start progress timer
        start_progress_timer(domain_name, drop_time)

        # Create 10 threads for this domain
        threads = []
        for i in range(10):
            timer = threading.Timer(sleep_seconds, register_domain, args=(domain_name, i + 1))
            threads.append(timer)
            timer.start()
        print(f"Started 10 threads for {domain_name}, waiting for {sleep_seconds:.2f} seconds until {drop_time}")

# Watchdog event handler for domains.json changes
class JsonFileHandler(FileSystemEventHandler):
    def __init__(self, restart_callback):
        self.restart_callback = restart_callback

    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith('domains.json'):
            print("domains.json modified, restarting process...")
            self.restart_callback()

# Main process loop
def main_loop():
    domains = load_domains()
    if not domains:
        print("No domains loaded, waiting for domains.json update...")
    else:
        process_domains(domains)

    observer = Observer()
    event_handler = JsonFileHandler(restart_callback=main_loop)
    observer.schedule(event_handler, path='domains.json', recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Interrupted, shutting down...")
        observer.stop()
    finally:
        observer.join()
        epp.logout()
        epp.disconnect()

if __name__ == "__main__":
    main_loop()