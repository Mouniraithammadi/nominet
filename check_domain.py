import logging
from pyepp import EppCommunicator, Contact, ContactData, Domain, DomainData

# Configure logging for detailed output
logging.basicConfig(level=logging.INFO)

# EPP configuration
CONFIG = {
    "server": "epp.nominet.org.uk",
    "port": "700",
}
TAG = "EXTRA"  # Replace with your actual registrar tag
PASSWORD = "J7#mJ2&pQ9!LxK"  # Replace with your actual password



# Initialize EPP communicator
epp = EppCommunicator(**CONFIG)

try:
    # Attempt to connect to the EPP server
    if epp.connect():
        logging.info("Connected to EPP server")
    else:
        logging.error("Failed to connect to EPP server")
        exit(1)
    
    # Login to EPP server with credentials
    if epp.login(TAG, PASSWORD):
        logging.info("Logged in to EPP server")
    else:
        logging.error("EPP login failed")
        epp.logout()
        exit(1)
    
    # Check contact info for contact ID "12862702"
    contact = Contact(epp)
    contact_result = contact.info("12862702")
    if contact_result:
        logging.info(f"Contact status: {contact_result.code} - {contact_result.message}")
        # Additional fields can be checked, such as name, email, etc.
    else:
        logging.warning("Failed to retrieve contact info")
    
    # Check availability of domain "theweddingscene.uk"
    domain = Domain(epp)
    domain_check = domain.check(["theweddingscene.uk"])
    if domain_check:
        for res in domain_check:
            if res.available:
                logging.info("Domain is available")
            else:
                logging.info("Domain is not available")
    else:
        logging.warning("Failed to check domain availability")
    
except Exception as e:
    logging.error(f"Error: {e}")
finally:
    # Ensure logout from EPP server
    epp.logout()
    logging.info("Logged out from EPP server")