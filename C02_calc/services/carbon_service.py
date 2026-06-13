"""
Carbon Intensity API service for UK carbon intensity data
"""

import requests
from datetime import datetime, date, timedelta
from flask import flash
from config import Config
from models import CarbonIntensityCache, db

class CarbonIntensityService:
    @staticmethod
    def fetch_current_intensity():
        """Fetch current carbon intensity from API"""
        try:
            response = requests.get(Config.CARBON_INTENSITY_API_URL, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return CarbonIntensityService._process_intensity_data(data)
            else:
                flash('Unable to fetch current carbon intensity data', 'warning')
                return None
                
        except requests.exceptions.RequestException as e:
            flash('Error connecting to carbon intensity API', 'warning')
            return None
    
    @staticmethod
    def _process_intensity_data(data):
        """Process carbon intensity data from API"""
        if not data or 'data' not in data or not data['data']:
            return None
        
        intensity_data = data['data'][0]
        
        processed_data = {
            'from': datetime.fromisoformat(intensity_data['from'].replace('Z', '+00:00')),
            'to': datetime.fromisoformat(intensity_data['to'].replace('Z', '+00:00')),
            'intensity': intensity_data['intensity'],
            'generation_mix': intensity_data.get('generationmix', [])
        }
        
        # Calculate fossil fuel percentage
        fossil_fuels = ['coal', 'gas', 'oil']
        fossil_percentage = 0
        total_percentage = 0
        
        for fuel in processed_data['generation_mix']:
            total_percentage += fuel['perc']
            if fuel['fuel'].lower() in fossil_fuels:
                fossil_percentage += fuel['perc']
        
        if total_percentage > 0:
            fossil_percentage = round((fossil_percentage / total_percentage) * 100, 2)
        
        processed_data['fossil_fuel_percentage'] = fossil_percentage
        processed_data['carbon_intensity'] = processed_data['intensity']['actual']
        
        return processed_data
    
    @staticmethod
    def update_intensity_cache():
        """Update carbon intensity cache with latest data"""
        current_data = CarbonIntensityService.fetch_current_intensity()
        
        if not current_data:
            return None
        
        today = date.today()
        
        # Check if we already have today's data
        existing = CarbonIntensityCache.query.filter_by(intensity_date=today).first()
        
        if existing:
            # Update existing record
            existing.carbon_intensity = current_data['carbon_intensity']
            existing.fossil_fuel_percentage = current_data['fossil_fuel_percentage']
            existing.updated_at = datetime.utcnow()
        else:
            # Create new record
            existing = CarbonIntensityCache(
                intensity_date=today,
                carbon_intensity=current_data['carbon_intensity'],
                fossil_fuel_percentage=current_data['fossil_fuel_percentage']
            )
            db.session.add(existing)
        
        try:
            db.session.commit()
            return existing
        except Exception as e:
            db.session.rollback()
            flash('Error updating carbon intensity cache', 'error')
            return None
    
    @staticmethod
    def get_cached_intensity(target_date=None):
        """Get cached carbon intensity data"""
        if not target_date:
            target_date = date.today()
        
        cached_data = CarbonIntensityCache.query.filter_by(intensity_date=target_date).first()
        
        if cached_data:
            return cached_data.to_dict()
        
        # If no cached data for today, try to fetch and cache it
        if target_date == date.today():
            updated = CarbonIntensityService.update_intensity_cache()
            if updated:
                return updated.to_dict()
        
        # Return default values if no data available
        return {
            'carbon_intensity': 250.0,  # Default average
            'fossil_fuel_percentage': 45.0,
            'intensity_level': 'Moderate',
            'tips': ['Carbon intensity data not available. Using average values.']
        }
    
    @staticmethod
    def get_historical_data(days=7):
        """Get historical carbon intensity data"""
        start_date = date.today() - timedelta(days=days)
        
        historical_data = CarbonIntensityCache.query.filter(
            CarbonIntensityCache.intensity_date >= start_date
        ).order_by(CarbonIntensityCache.intensity_date.asc()).all()
        
        return [data.to_dict() for data in historical_data]
    
    @staticmethod
    def get_energy_saving_tips(intensity_data):
        """Get energy saving tips based on carbon intensity"""
        tips = []
        intensity = intensity_data.get('carbon_intensity', 250)
        fossil_percent = intensity_data.get('fossil_fuel_percentage', 45)
        
        # General tips
        tips.extend([
            "Turn off lights when not in use",
            "Unplug electronics when not in use",
            "Use energy-efficient LED bulbs",
            "Lower thermostat by 1°C to save energy",
            "Wash clothes at 30°C instead of 40°C"
        ])
        
        # Intensity-based tips
        if intensity > 300:
            tips.extend([
                "Delay using high-energy appliances until intensity drops",
                "Consider using battery power if available",
                "Avoid charging electric vehicles during peak intensity"
            ])
        elif intensity < 150:
            tips.extend([
                "Good time to run high-energy appliances",
                "Consider charging devices now",
                "Good time for laundry and dishwashing"
            ])
        
        # Fossil fuel-based tips
        if fossil_percent > 60:
            tips.append("High fossil fuel usage - consider reducing overall consumption")
        
        return tips[:5]  # Return top 5 tips
