
#api call test file, also DVLA api calls are deactivated after a period of inactivity
#use this file to keep api alive during app development

import requests

DVLA_API_KEY = 'N32UNoTZtQWscdielLqI4gMyBsnkbhn1j3x1R765'
DVLA_API_URL = 'https://driver-vehicle-licensing.api.gov.uk/vehicle-enquiry/v1/vehicles'


registration = input("vehicle reg: ").strip().upper()

api_settings = {'x-api-key': DVLA_API_KEY,'Content-Type': 'application/json'}

data = {'registrationNumber': registration}

response = requests.post(DVLA_API_URL, headers=api_settings, json=data)

if response.status_code == 200:
    vehicle_data = response.json()
    print("\nVehicle Information:")
    for key, value in vehicle_data.items():
        print(f"{key}: {value}")
else:
    print(f"Error: {response.status_code} - {response.text}")