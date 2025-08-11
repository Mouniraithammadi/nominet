import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pyepp import EppCommunicator, Domain, DomainData
from tqdm import tqdm

# Helper function to format time left in hours, minutes, seconds
def format_time(seconds):
    if seconds < 0:
        return "0s"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}h {minutes}m {seconds}s"

# EPP configuration for connecting to the Nominet EPP server
config = {
    "server": "epp.nominet.org.uk",
    "port": "700",
}
epp = EppCommunicator(**config)
tag = "EXTRA"
password = "J7#mJ2&pQ9!LxK"
CONTACT_ID = "128627002"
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

# Register domain function (thread-safe with epp_lock)
def register_domain(domain_name):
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
            print(f"Successfully registered {domain_name} at {datetime.now(timezone.utc)}")
        else:
            print(f"Failed to register {domain_name} at {datetime.now(timezone.utc)}")

# Launch 10 threads to attempt registration for a domain
def launch_10_threads(domain_name):
    for _ in range(10):
        thread = threading.Thread(target=register_domain, args=(domain_name,))
        thread.start()

# Run registration attempts for a domain every 2 seconds
def run_attempts(domain_name, drop_time):
    # Continue attempts until drop_time is reached
    while True:
        now = datetime.now(timezone.utc)
        if now >= drop_time:
            break
        launch_10_threads(domain_name)
        time.sleep(2)  # Wait 2 seconds before the next attempt

# Main function to process domains
def main():
    # Load domains from JSON file
    domains_data = load_domains()
    if not domains_data:
        print("No domains loaded.")
        epp.logout()
        epp.disconnect()
        exit(1)

    # Prepare domain list with tqdm bars
    domain_list = []
    now = datetime.now(timezone.utc)
    for i, item in enumerate(domains_data):
        domain_name = item['domain']
        drop_time_str = item['expiry']
        try:
            drop_time = datetime.fromisoformat(drop_time_str.replace('Z', '+00:00'))
        except ValueError as e:
            print(f"Invalid expiry format for {domain_name}: {e}")
            continue

        # Create tqdm bar for this domain to show time left
        time_left = (drop_time - now).total_seconds()
        bar = tqdm(total=1, desc=f"Domain {domain_name} expires in {format_time(time_left)}", position=i, leave=True)
        domain_list.append((domain_name, drop_time, bar))

        # Schedule registration attempts to start 30 seconds before drop_time
        start_time = drop_time - timedelta(seconds=30)
        delay = max(0, (start_time - now).total_seconds())
        timer = threading.Timer(delay, run_attempts, args=(domain_name, drop_time))
        timer.start()

    # Main loop to update tqdm bars every 10 seconds
    try:
        while True:
            now = datetime.now(timezone.utc)
            for domain_name, drop_time, bar in domain_list:
                time_left = (drop_time - now).total_seconds()
                if time_left > 0:
                    bar.set_description(f"Domain {domain_name} expires in {format_time(time_left)}")
                else:
                    bar.set_description(f"Domain {domain_name} has expired")
                bar.refresh()
            time.sleep(10)
    except KeyboardInterrupt:
        print("Interrupted, shutting down...")
    finally:
        epp.logout()
        epp.disconnect()
def register_domain_immediate(domain_name):
    with epp_lock:
        domain = Domain(epp)
        domain_create_params = DomainData(
            domain_name=domain_name,
            registrant=CONTACT_ID,
            admin=CONTACT_ID,
            tech=CONTACT_ID,
            period=2,
        )
        response = domain.create(domain_create_params)
        print(f"Registration attempt for {domain_name} at {datetime.now(timezone.utc)}")
        return response
if __name__ == "__main__":
    main()