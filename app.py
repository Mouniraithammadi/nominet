# domain_list_app.py

import streamlit as st
import json
from datetime import datetime

DOMAINS_FILE = "domains.json"

def load_domains():
    """Load the domains list from JSON file."""
    try:
        with open(DOMAINS_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []  # start with empty list if file not found

def save_domains(domains):
    """Save the domains list to JSON file."""
    with open(DOMAINS_FILE, "w") as f:
        json.dump(domains, f, indent=2)

def main():
    st.title("Drop Catch Domain List")
    domains = load_domains()

    # Display current domains in a table
    if domains:
        st.write("### Watching these domains:")
        for idx, entry in enumerate(domains, 1):
            st.write(f"{idx}. **{entry['domain']}** (expires {entry['expiry']})")
    else:
        st.write("No domains in the list. Use the form below to add one.")

    st.write("---")
    st.write("## Add a new domain to watch")
    # Form to add a new domain
    with st.form("add_domain_form", clear_on_submit=True):
        new_domain = st.text_input("Domain name (e.g. example.co.uk)")
        # Using text input for expiry in ISO format; you could also use date_input+time_input
        new_expiry = st.text_input("Expiry (UTC, ISO format e.g. 2025-07-23T07:30:00Z)")
        submitted = st.form_submit_button("Add Domain")
        if submitted:
            if not new_domain or not new_expiry:
                st.error("Both domain and expiry time are required")
            else:
                # Append new entry and save
                domains.append({"domain": new_domain, "expiry": new_expiry})
                save_domains(domains)
                st.success(f"Added {new_domain} (expires {new_expiry})")
                st.rerun()  # refresh to show updated list

    st.write("---")
    st.write("## Remove domains")
    # Multiselect for removal
    domain_names = [entry['domain'] for entry in domains]
    to_remove = st.multiselect("Select domains to remove", options=domain_names)
    if st.button("Remove selected"):
        if to_remove:
            domains = [d for d in domains if d['domain'] not in to_remove]
            save_domains(domains)
            st.success(f"Removed: {', '.join(to_remove)}")
            st.rerun()
        else:
            st.info("No domain selected for removal")

if __name__ == "__main__":
    main()
