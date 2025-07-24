# app.py
import streamlit as st
from tools import load_tasks, save_tasks, run_due_tasks
from datetime import datetime, timezone

st.title("UK Drop Catcher")

if 'cfg' not in st.session_state:
    st.session_state.cfg = {
        "server":"epp.nominet.org.uk","port":700,
        "client_cert":"","client_key":"",
        "user":"","password":""
    }

with st.expander("EPP Settings"):
    for k in ['client_cert','client_key','user','password']:
        st.session_state.cfg[k] = st.text_input(k, st.session_state.cfg[k])

tasks = load_tasks()
st.subheader("Scheduled Domains")
for t in tasks:
    st.write(f"{t['domain']} -> {t['expiry']} UTC")

if st.button("Add Domain"):
    dom= st.text_input("Domain (e.g. example.uk)")
    exp= st.text_input("Expiry (YYYY-MM-DDTHH:MM:SS+00:00)")
    if dom and exp:
        tasks.append({"domain":dom,"expiry":exp})
        save_tasks(tasks)
        st.experimental_rerun()

st.subheader("Catch Now")
if st.button("Run due catches"):
    res = run_due_tasks(st.session_state.cfg)
    for d, ok in res.items():
        st.write(f"{d}: {'✅' if ok else '❌'}")
        
        
lHxSEJKxRoBDVRsLWTxBwRmTrsU
