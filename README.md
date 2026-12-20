# Nominet Domain Watchlist

A Streamlit interface for tracking domain expiry times, with separate Python experiments for checking domain availability and submitting registration requests through EPP.

## Try the watchlist

Review [requirments.txt](requirments.txt) and install Streamlit in a virtual environment. Work on a copy of `domains.json` so the original watchlist stays intact.

```bash
python -m streamlit run app.py
```

Enter a domain and an expiry timestamp in UTC. An example record looks like this.

```json
{"domain": "example.co.uk", "expiry": "2030-01-15T09:30:00Z"}
```

Reload the dashboard to confirm that the entry was saved. The timestamp records when to check the domain. It does not guarantee that the domain will be available.

## Registry operations

- [app.py](app.py) reads and writes the watchlist.
- [nominet_epp.py](nominet_epp.py) implements availability checks and registration calls.
- [main.py](main.py) and [catch_domain.py](catch_domain.py) contain separate scheduling experiments.
- [tools.py](tools.py) uses a separate `tasks.json` file for due tasks.

Keep registry credentials outside the repository. Use a registry test environment when developing the EPP integration. Live registration requests can create billable transactions, so leave those scripts stopped when testing only the dashboard.

## Check a saved expiry

Use a disposable watchlist containing a future UTC timestamp. Save the entry, restart the dashboard and compare the stored timestamp with the displayed value. This tests local time handling without contacting the registry.

---

**Topics** · [python](https://github.com/topics/python) · [streamlit](https://github.com/topics/streamlit) · [domain-names](https://github.com/topics/domain-names) · [epp](https://github.com/topics/epp)
