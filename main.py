import json
import time
from datetime import datetime, timedelta , timezone
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm
from nominet_epp import check_domain_availability, register_domain

import helpers.date_helper
import helpers.file_helper
import helpers.string_helper
import helpers.validation_helper

# Configuration variables

REQUESTS_PER_DOMAIN = 2
DELAY_BETWEEN_REQUESTS = 0.05  # 50 ms
PRE_EXPIRE_TIME = 30  # seconds before expiry to start registration

# Load domains from JSON file
with open("domains.json", "r") as file:
    domains = json.load(file)

def register(domain):
    with ThreadPoolExecutor(max_workers=REQUESTS_PER_DOMAIN) as executor:
        futures = [executor.submit(register_domain, domain) for _ in range(REQUESTS_PER_DOMAIN)]
        for future in futures:
            future.result()

def schedule_registration(domain_info):
    expiry_time = datetime.strptime(domain_info["expiry"], "%Y-%m-%dT%H:%M:%SZ")
    expiry_time = expiry_time.replace(tzinfo=timezone.utc)

    # Now you can safely subtract
    time_to_wait = (expiry_time - timedelta(seconds=PRE_EXPIRE_TIME) - datetime.now(timezone.utc)).total_seconds()
    if time_to_wait > 0:
        time.sleep(time_to_wait)
    
    while True:
        register(domain_info["domain"])
        time.sleep(DELAY_BETWEEN_REQUESTS)
        # Check if 60 seconds have passed since the expiry time
        if (datetime.now(timezone.utc)- expiry_time).total_seconds() > 60:
            break


with ThreadPoolExecutor(max_workers=len(domains)) as executor:
    futures = []
    for domain_info in domains:
        futures.append(executor.submit(schedule_registration, domain_info))
    
    for future in tqdm(futures, desc="Registering domains", unit="domain"):
        future.result()
