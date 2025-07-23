# app.py
import streamlit as st
from tools import load_tasks, save_tasks, catch_domain
from concurrent.futures import ThreadPoolExecutor
import threading, json, time

# UI
st.title("UK Drop Catcher")
tasks = load_tasks()
if st.button("Reload tasks"):
    tasks = load_tasks()
for t in tasks:
    st.write(f"{t['domain']} – expires {t['expiry']}")
    if st.button(f"Catch {t['domain']}"):
        with ThreadPoolExecutor(max_workers=5) as ex:
            ex.submit(catch_domain, t, st.session_state.server_cfg)
        st.success(f"Started catcher for {t['domain']}")

# Admin panel
if 'server_cfg' not in st.session_state:
    st.session_state.server_cfg = {
        'server':'epp.nominet.org.uk', 'port':700,
        'client_cert':st.text_input("Path to cert",""),
        'client_key':st.text_input("Path to key",""),
        'user':st.text_input("EPP user",""),
        'password':st.text_input("EPP password",""),
    }
if st.button("Save tasks"):
    new = st.text_area("Edit tasks JSON", json.dumps(tasks, indent=2))
    save_tasks(json.loads(new))
