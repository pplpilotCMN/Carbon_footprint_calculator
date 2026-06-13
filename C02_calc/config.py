import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database configuration - XAMPP MySQL
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or ''
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'carbon_footprint_calculator'
    
    # Use mysql-connector with XAMPP MySQL socket
    SQLALCHEMY_DATABASE_URI = f'mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}/{MYSQL_DB}?unix_socket=/Applications/XAMPP/xamppfiles/var/mysql/mysql.sock&charset=utf8mb4'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # API Keys
    DVLA_API_KEY = os.environ.get('DVLA_API_KEY') or 'N32UNoTZtQWscdielLqI4gMyBsnkbhn1j3x1R765'
    DVLA_API_URL = 'https://driver-vehicle-licensing.api.gov.uk/vehicle-enquiry/v1/vehicles'
    
    # No API key needed
    CARBON_INTENSITY_API_URL = 'https://api.carbonintensity.org.uk/intensity'
    
    # Accommodation emission factors (kg CO2 per year - UK averages)
    ACCOMMODATION_EMISSIONS = {
        'detached': 6000,      # kg CO2/year for detached house
        'semi_detached': 4500, # kg CO2/year for semi-detached
        'terraced': 3500,      # kg CO2/year for terraced house
        'flat': 2500,          # kg CO2/year for flat/apartment
        'other': 3000          # kg CO2/year for other accommodation
    }
