"""
DVLA API service for vehicle information lookup
"""

import requests
from flask import flash
from config import Config

class DVLAService:
    @staticmethod
    def lookup_vehicle(registration_number):
        """Lookup vehicle information using DVLA API"""
        if not registration_number:
            flash('Please enter a vehicle registration number', 'error')
            return None
        
        # Clean registration number
        registration_number = registration_number.strip().upper().replace(' ', '')
        
        headers = {
            'x-api-key': Config.DVLA_API_KEY,
            'Content-Type': 'application/json'
        }
        
        data = {
            'registrationNumber': registration_number
        }
        
        try:
            response = requests.post(
                Config.DVLA_API_URL,
                headers=headers,
                json=data,
                timeout=10
            )
            
            if response.status_code == 200:
                vehicle_data = response.json()
                return DVLAService._process_vehicle_data(vehicle_data, registration_number)
            elif response.status_code == 404:
                flash('Vehicle not found. Please check the registration number.', 'error')
            elif response.status_code == 400:
                flash('Invalid registration number format.', 'error')
            elif response.status_code == 429:
                flash('Too many requests. Please try again later.', 'error')
            else:
                flash('Error retrieving vehicle information. Please try again.', 'error')
                
        except requests.exceptions.Timeout:
            flash('Request timed out. Please try again.', 'error')
        except requests.exceptions.ConnectionError:
            flash('Connection error. Please check your internet connection.', 'error')
        except requests.exceptions.RequestException as e:
            flash(f'Error: {str(e)}', 'error')
        
        return None
    
    @staticmethod
    def _process_vehicle_data(vehicle_data, registration_number):
        """Process and validate vehicle data from DVLA API"""
        required_fields = ['make', 'fuelType']
        
        for field in required_fields:
            if field not in vehicle_data or not vehicle_data[field]:
                flash(f'Vehicle data incomplete: missing {field}', 'error')
                return None
        
        # Handle electric vehicles that may not have CO2 emissions
        fuel_type = vehicle_data.get('fuelType', '').lower()
        is_electric = any(electric_term in fuel_type for electric_term in ['electric', 'battery'])
        
        # For electric vehicles, set CO2 emissions to 0 if not provided
        co2_emissions = vehicle_data.get('co2Emissions')
        if co2_emissions is None and is_electric:
            co2_emissions = 0
        elif co2_emissions is None:
            flash('Vehicle data incomplete: missing co2Emissions', 'error')
            return None
        
        # Extract relevant information
        processed_data = {
            'registration_number': registration_number,
            'make': vehicle_data.get('make', '').title(),
            'model': vehicle_data.get('model', '').title(),
            'fuel_type': vehicle_data.get('fuelType', '').title(),
            'co2_emissions': float(co2_emissions),
            'colour': vehicle_data.get('colour', '').title(),
            'year_of_manufacture': vehicle_data.get('yearOfManufacture'),
            'engine_capacity': vehicle_data.get('engineCapacity'),
            'tax_status': vehicle_data.get('taxStatus'),
            'mot_status': vehicle_data.get('motStatus')
        }
        
        # For electric vehicles, show a special message
        if is_electric:
            flash('Electric vehicle detected! Zero emissions for this vehicle.', 'success')
        else:
            flash('Vehicle information retrieved successfully!', 'success')
            
        return processed_data
    
    @staticmethod
    def calculate_journey_emissions(co2_emissions_g_km, distance_km, is_miles=False):
        """Calculate CO2 emissions for a journey"""
        if is_miles:
            # Convert miles to km
            distance_km = distance_km * 1.60934
        
        # Convert g/km to kg for the journey
        co2_kg = (co2_emissions_g_km / 1000) * distance_km
        return round(co2_kg, 2)
    
    @staticmethod
    def get_default_transport_emissions(transport_type, distance_km, is_miles=False):
        """Get emissions for default transport types"""
        if is_miles:
            distance_km = distance_km * 1.60934
        
        emissions_per_km = {
            'bus': 0.08,      # kg CO2 per km
            'train': 0.035,   # kg CO2 per km
            'cycle': 0.0,     # kg CO2 per km
            'walk': 0.0       # kg CO2 per km
        }
        
        co2_kg = emissions_per_km.get(transport_type, 0) * distance_km
        return round(co2_kg, 2)
