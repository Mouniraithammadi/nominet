import threading
from datetime import datetime, timezone
from pyepp import EppCommunicator, Domain, DomainData
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('domain_registration.log'),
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

# Thread lock for EPP operations
epp_lock = threading.Lock()

def register_domain_immediate(domain_name, epp):
    """
    Immediately attempt to register a domain using the provided EPP communicator.
    
    Args:
        domain_name (str): The domain name to register (e.g., 'example.uk')
        epp (EppCommunicator): An initialized EPP communicator object
    
    Returns:
        bool: True if registration is successful, False otherwise
    """
    with epp_lock:
        try:
            domain = Domain(epp)
            domain_create_params = DomainData(
                domain_name=domain_name,
                registrant=CONTACT_ID,
                admin=CONTACT_ID,
                tech=CONTACT_ID,
                period=1,
            )
            result = domain.create(domain_create_params)
            if result and result.code == 1000:
                logger.info(f"Successfully registered {domain_name} at {datetime.now(timezone.utc)}")
                return True
            else:
                logger.warning(f"Failed to register {domain_name}: {result.message if result else 'No result'} (code: {result.code if result else 'N/A'})")
                return False
        except Exception as e:
            logger.error(f"Error registering {domain_name}: {e}")
            return False

# Example usage
def main():
    # Initialize EPP communicator
    epp = EppCommunicator(**CONFIG)
    
    try:
        # Connect to EPP server
        if not epp.connect():
            logger.error("Failed to connect to EPP server")
            return
        
        # Login to EPP server
        if not epp.login(TAG, PASSWORD):
            logger.error("EPP login failed")
            epp.logout()
            return
        
        # Attempt to register a domain
        domain_name = "theweddingscene.uk"
        result = register_domain_immediate(domain_name, epp)
        logger.info(f"Registration result for {domain_name}: {'Success' if result else 'Failed'}")
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
    finally:
        try:
            epp.logout()
            logger.info("Logged out from EPP server")
        except Exception as e:
            logger.error(f"Error during logout: {e}")

if __name__ == "__main__":
    main()