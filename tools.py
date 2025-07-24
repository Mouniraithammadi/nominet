# tools.py
import json, threading
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pyepp import EppCommunicator

TASKS_FILE = 'tasks.json'

def load_tasks():
    return json.load(open(TASKS_FILE, 'r'))

def save_tasks(tasks):
    json.dump(tasks, open(TASKS_FILE, 'w'), indent=2)

def is_due(expiry_str):
    dt = datetime.fromisoformat(expiry_str)
    return datetime.now(timezone.utc) >= dt

def catch_domain(task, cfg):
    e = EppCommunicator(**cfg)
    e.connect(); e.login(cfg['user'], cfg['password'])
    ok = e.domain.check([task['domain']])[0].get('avail') == '1'
    if ok:
        e.domain.create(domain_name=task['domain'], ...)
    e.close()
    return ok

def run_due_tasks(cfg, max_workers=10):
    tasks = load_tasks()
    due = [t for t in tasks if is_due(t['expiry'])]
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(catch_domain, t, cfg): t['domain'] for t in due}
        for f in futures:
            results[futures[f]] = f.result()
    return results
