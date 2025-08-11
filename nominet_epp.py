


from datetime import date
import datetime
from pyepp import EppCommunicator
from pyepp.domain import Domain, DomainData, DSRecordData, DNSSECAlgorithm, DigestTypeEnum
from pyepp.contact import Contact, ContactData, PostalInfoData, AddressData

config = {
    "server": "epp.nominet.org.uk",
    "port": "700"
}
contact_id = "Mounir"
tag = "EXTRA"
password = "J7#mJ2&pQ9!LxK"
def check_domain_availability( domain_name: str):
  now = datetime.datetime.now(datetime.timezone.utc)
  epp = EppCommunicator(**config)

  connect = epp.connect()
  login = epp.login(tag, password)
  # Sends a hello request and receive greeting in respond
    
  domain = Domain(epp)
  # Check domains availability
  domain_check = domain.check([domain_name])
  wast_time = (datetime.datetime.now(datetime.timezone.utc) - now).total_seconds()
  
  return domain_check.result_data , wast_time

def register_domain(domain_name , period =  1):
  
  
    
  epp = EppCommunicator(**config)

  connect = epp.connect()
  login = epp.login(tag, password)
  # Sends a hello request and receive greeting in respond
    
  domain = Domain(epp)
  # Check domains availability
  domain_check = domain.check([domain_name])
  # print(domain_check.result_data)
  # Create a new domain name
  domain_create_params = DomainData(
      domain_name=domain_name,
      registrant=contact_id,
      admin=contact_id,
      tech=contact_id,
      billing=contact_id,
      period=period
      
    
  )
  domain_create = domain.create(domain_create_params)
  return domain_create

if __name__ == "__main__":
  domaisn = "decoratorsnotebook.co.uk"
  print(check_domain_availability(domaisn))

# # # Check contacts availability
# contact_check = contact.check(['Mounir', 'contact-2', 'contact-3'])
# print(contact_check)
# # Create a new contact
# contact_create_params = ContactData(
#     id='Mounir',
#     email='aithamadimounir2@gmail.com',
#     postal_info=PostalInfoData(
#         name='Mounir',
#         organization='vimal',
#         address=AddressData(
#             street_1='18 Registrar Street',
#             street_2='Registrar CBD',
#             city='Registrar',
#             country_code='NZ',
#             province='Registrar',
#             postal_code='6011'
#         ),
#     ),
#     phone='+212.644649766'
# )
# contact_create = contact.create(contact_create_params)
# print(contact_create)

# # Get contact details
# contact_info = contact.info('Mounir')

# Renew a domain name
# renew_domain = domain.renew(domain_name='example-1.nz', expiry_date=date(2024, 2, 23), period=2)