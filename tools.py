
from pyepp import EppCommunicator
import json

# load/save tasks
def load_tasks():
    with open('domains.json') as f: return json.load(f)

def save_tasks(tasks):
    with open('domains.json','w') as f: json.dump(tasks, f, indent=2)

# EPP register attempt
def catch_domain(task, server_cfg):
    epp = EppCommunicator(**server_cfg)
    epp.connect(); epp.login(task['tag'], task['password'])
    resp = epp.domain.check([task['domain']])
    if resp[0]['avail'] == '1':
        epp.domain.create(...)  # build full create parameters
    epp.close()
    return resp