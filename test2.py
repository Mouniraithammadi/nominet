
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pyepp import EppCommunicator, Domain, DomainData
import requests
import csv
import gzip
import hashlib
from tqdm import tqdm
import logging
from concurrent.futures import ThreadPoolExecutor
import schedule

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('domain_catcher.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# EPP configuration
CONFIG = {
    "server": "epp.nominet.org.uk",
    "port": "700",
}
TAG = "EXTRA"
PASSWORD = "J7#mJ2&pQ9!LxK"
CONTACT_ID = "128627002"
NUM_EPP_CONNECTIONS = 10
DROP_LIST_URL = "https://droplists.nominet.uk/current/uk.csv.gz"
CHECKSUM_URL = "https://droplists.nominet.uk/current/uk.csv.gz.sha256"
MAX_ATTEMPTS_PER_DOMAIN = 100  # Limit attempts to stay within Nominet's 1,000 failed create limit

# Global counters for rate limiting
failed_attempts = 0
failed_attempts_lock = threading.Lock()
def reconnect_epp(epp):
    try:
        epp.logout()
        if epp.connect():
            if epp.login(TAG, PASSWORD):
                logger.info("Reconnected and logged in to EPP server")
                return True
        logger.error("Failed to reconnect or login to EPP server")
        return False
    except Exception as e:
        logger.error(f"Error reconnecting to EPP server: {e}")
        return False
# Helper function to format time left
def format_time(seconds):
    if seconds < 0:
        return "0s"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}h {minutes}m {seconds}s"
# Add this lock definition at the top of the file with other global variables
epp_lock = threading.Lock()

def register_domain_immediate(domain_name):
    with epp_lock:
        domain = Domain(epp)
        domain_create_params = DomainData(
            domain_name=domain_name,
            registrant=CONTACT_ID,
            admin=CONTACT_ID,
            tech=CONTACT_ID,
            period=1,
        )
        response = domain.create(domain_create_params)
        print(f"Registration attempt for {domain_name} at {datetime.now(timezone.utc)}")
        return response
# Verify checksum of downloaded file
def verify_checksum(file_path, checksum_url):
    try:
        response = requests.get(checksum_url, timeout=10)
        response.raise_for_status()
        expected_checksum = response.text.strip().split()[0]
        with open(file_path, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()
        return file_hash == expected_checksum
    except Exception as e:
        logger.error(f"Failed to verify checksum: {e}")
        return False

# Download and parse Nominet's drop list
def download_drop_list():
    for attempt in range(3):  # Retry up to 3 times
        try:
            # Download drop list
            response = requests.get(DROP_LIST_URL, timeout=10)
            response.raise_for_status()
            file_path = 'drop_list.csv.gz'
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            # Verify checksum
            if not verify_checksum(file_path, CHECKSUM_URL):
                logger.warning("Checksum verification failed")
                continue
                
            with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader)  # Skip header
                return {row[1].lower(): row[2] for row in reader}  # Columns: roid, domain, drop_time
        except Exception as e:
            logger.error(f"Attempt {attempt+1} failed to download drop list: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
    logger.error("All attempts to download drop list failed")
    return {}

# Load domains from JSON file
def load_domains():
    try:
        with open('domains.json', 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading domains.json: {e}")
        return []

# Register domain function

def register_domain(domain_name, epp, success_flag, lock, attempt_count):
    global failed_attempts
    with lock:
        if success_flag.is_set() or attempt_count[domain_name] >= MAX_ATTEMPTS_PER_DOMAIN:
            return False
        domain = Domain(epp)
        domain_create_params = DomainData(
            domain_name=domain_name,
            registrant=CONTACT_ID,
            admin=CONTACT_ID,
            tech=CONTACT_ID,
            period=1
        )
        try:
            result = domain.create(domain_create_params)
            if result and result.code == 1000:
                logger.info(f"Successfully registered {domain_name} at {datetime.now(timezone.utc)}")
                success_flag.set()
                return True
            else:
                with failed_attempts_lock:
                    failed_attempts += 1
                    attempt_count[domain_name] += 1
                if result:
                    logger.warning(f"Failed to register {domain_name} (attempt {attempt_count[domain_name]}/{MAX_ATTEMPTS_PER_DOMAIN}): {result.message} (code: {result.code})")
                    if result.code == 2302:
                        logger.info(f"Stopping attempts for {domain_name} as it is already registered")
                        success_flag.set()  # Prevent further attempts
                else:
                    logger.warning(f"Failed to register {domain_name} (attempt {attempt_count[domain_name]}/{MAX_ATTEMPTS_PER_DOMAIN}): No result received")
                return False
        except Exception as e:
            with failed_attempts_lock:
                failed_attempts += 1
                attempt_count[domain_name] += 1
            logger.error(f"Error registering {domain_name} (attempt {attempt_count[domain_name]}/{MAX_ATTEMPTS_PER_DOMAIN}): {e}")
            if "Cannot connect to server" in str(e):
                if reconnect_epp(epp):
                    logger.info(f"Retrying registration for {domain_name} after reconnect")
                    return register_domain(domain_name, epp, success_flag, lock, attempt_count)
            return False
# def register_domain(domain_name, epp, success_flag, lock, attempt_count):
#     global failed_attempts
#     with lock:
#         if success_flag.is_set() or attempt_count[domain_name] >= MAX_ATTEMPTS_PER_DOMAIN:
#             return False
#         domain = Domain(epp)
#         domain_create_params = DomainData(
#             domain_name=domain_name,
#             registrant=CONTACT_ID,
#             admin=CONTACT_ID,
#             tech=CONTACT_ID,
#             period=1
#             # Nameservers omitted for speed
#         )
#         try:
#             result = domain.create(domain_create_params)
#             if result:
#                 logger.info(f"Successfully registered {domain_name} at {datetime.now(timezone.utc)}")
#                 success_flag.set()
#                 return True
#             else:
#                 with failed_attempts_lock:
#                     failed_attempts += 1
#                     attempt_count[domain_name] += 1
#                 logger.warning(f"Failed to register {domain_name} (attempt {attempt_count[domain_name]}/{MAX_ATTEMPTS_PER_DOMAIN}) at {datetime.now(timezone.utc)}")
#                 return False    
#         except Exception as e:
#             with failed_attempts_lock:
#                 failed_attempts += 1
#                 attempt_count[domain_name] += 1
#             logger.error(f"Error registering {domain_name} (attempt {attempt_count[domain_name]}/{MAX_ATTEMPTS_PER_DOMAIN}): {e}")
#             return False

# Launch registration attempts at drop time
def launch_attempts(domain_name, drop_time, epp_list, success_flag, lock, attempt_count):
    now = datetime.now(timezone.utc)
    delay = (drop_time - now).total_seconds() - 1  # Start 100ms early
    if delay > 0:
        logger.info(f"Waiting {delay:.2f} seconds for {domain_name} drop time")
        time.sleep(delay)
    
    logger.info(f"Launching registration attempts for {domain_name} at {datetime.now(timezone.utc)}")
    with ThreadPoolExecutor(max_workers=len(epp_list)) as executor:
        futures = [executor.submit(register_domain, domain_name, epp, success_flag, lock, attempt_count) for epp in epp_list]
        results = [f.result() for f in futures]
    # if any(results):
    #     logger.info(f"Registration successful for {domain_name}")
    # else:
    #     logger.warning(f"All registration attempts failed for {domain_name}")

# Schedule periodic drop list updates
def schedule_drop_list_update():
    schedule.every().day.at("00:00").do(download_drop_list)
    while True:
        schedule.run_pending()
        time.sleep(60)

# Main function
def main():
    global failed_attempts
    # Initialize multiple EPP communicators
    epp_list = []
    lock = threading.Lock()
    for i in range(NUM_EPP_CONNECTIONS):
        epp = EppCommunicator(**CONFIG)
        try:
            if epp.connect():
                if epp.login(TAG, PASSWORD):
                    epp_list.append(epp)
                    logger.info(f"EPP connection {i+1} established")
                else:
                    logger.error(f"EPP connection {i+1} login failed")
                    
            else:
                logger.error(f"EPP connection {i+1} failed")
        except Exception as e:
            logger.error(f"Error setting up EPP connection {i+1}: {e}")
    
    if not epp_list:
        logger.error("No EPP connections established. Exiting.")
        return
    # epp_list = [p for p in epp_list for i in range(10)]
    # Load domains
    domains_data = load_domains()
    if not domains_data:
        logger.error("No domains loaded. Exiting.")
        for epp in epp_list:
            try:
                epp.logout()
                
            except:
                pass
        return

    # Download drop list
    drop_list = download_drop_list()
    attempt_count = {item['domain'].lower(): 0 for item in domains_data}

    # Start drop list update scheduler in a separate thread
    threading.Thread(target=schedule_drop_list_update, daemon=True).start()

    # Process domains
    domain_list = []
    now = datetime.now(timezone.utc)
    for i, item in enumerate(domains_data):
        domain_name = item['domain'].lower()
        if domain_name in drop_list:
            try:
                drop_time = datetime.fromisoformat(drop_list[domain_name].replace('Z', '+00:00'))
                time_left = (drop_time - now).total_seconds()
                bar = tqdm(total=1, desc=f"Domain {domain_name} drops in {format_time(time_left)}", position=i, leave=True)
                domain_list.append((domain_name, drop_time, bar))
                success_flag = threading.Event()
                timer = threading.Timer(0, launch_attempts, args=(domain_name, drop_time, epp_list, success_flag, lock, attempt_count))
                timer.start()
            except ValueError as e:
                logger.error(f"Invalid drop time format for {domain_name}: {e}")
        else:
            logger.warning(f"{domain_name} not in drop list. Estimating drop time.")
            try:
                expiry = datetime.fromisoformat(item['expiry'].replace('Z', '+00:00'))
                estimated_drop = expiry + timedelta(days=95)  # 90 days + 5 days pending delete
                time_left = (estimated_drop - now).total_seconds()
                bar = tqdm(total=1, desc=f"Domain {domain_name} estimated drop in {format_time(time_left)}", position=i, leave=True)
                domain_list.append((domain_name, estimated_drop, bar))
            except ValueError as e:
                logger.error(f"Invalid expiry format for {domain_name}: {e}")

    # Update progress bars
    try:
        while True:
            now = datetime.now(timezone.utc)
            for domain_name, drop_time, bar in domain_list:
                time_left = (drop_time - now).total_seconds()
                if time_left > 0:
                    bar.set_description(f"Domain {domain_name} drops in {format_time(time_left)}")
                else:
                    bar.set_description(f"Domain {domain_name} has dropped")
                bar.refresh()
            if failed_attempts > 900:  # Warn before hitting Nominet's 1,000 limit
                logger.warning(f"Approaching rate limit: {failed_attempts} failed attempts")
            time.sleep(2)
    except KeyboardInterrupt:
        logger.info("Interrupted, shutting down...")
    finally:
        for epp in epp_list:
            try:
                epp.logout()
                
            except:
                pass

if __name__ == "__main__":
    main()
