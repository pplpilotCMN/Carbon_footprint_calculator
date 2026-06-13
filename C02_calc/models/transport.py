from . import db
from datetime import datetime

class Transport(db.Model):
    __tablename__ = 'transport'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    vehicle_registration = db.Column(db.String(20), unique=True)
    make = db.Column(db.String(100))
    model = db.Column(db.String(100))
    fuel_type = db.Column(db.String(50))
    co2_emissions = db.Column(db.Numeric(8, 2))  # g/km
    is_default = db.Column(db.Boolean, default=False)
    default_type = db.Column(db.Enum('bus', 'cycle', 'walk', 'train'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def calculate_journey_co2(self, distance_km):
        """Calculate CO2 emissions for a journey in kg"""
        if self.is_default:
            # Default transport types have zero or minimal emissions
            if self.default_type in ['cycle', 'walk']:
                return 0.0
            elif self.default_type == 'bus':
                return 0.08 * distance_km  # Average bus emissions
            elif self.default_type == 'train':
                return 0.035 * distance_km  # Average train emissions
        
        # Personal vehicle calculation (convert g/km to kg/km)
        if self.co2_emissions:
            return (float(self.co2_emissions) / 1000) * distance_km
        
        return 0.0
    
    def get_display_name(self):
        """Get display name for the transport method"""
        if self.is_default:
            return self.default_type.capitalize()
        elif self.vehicle_registration:
            return f"{self.make} {self.model} ({self.vehicle_registration})"
        return "Unknown Transport"
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'vehicle_registration': self.vehicle_registration,
            'make': self.make,
            'model': self.model,
            'fuel_type': self.fuel_type,
            'co2_emissions': float(self.co2_emissions) if self.co2_emissions else None,
            'is_default': self.is_default,
            'default_type': self.default_type,
            'display_name': self.get_display_name(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        if self.is_default:
            return f'<Transport {self.default_type}>'
        return f'<Transport {self.make} {self.model} - {self.co2_emissions}g/km>'
