from . import db
from datetime import datetime

class ActivityType(db.Model):
    __tablename__ = 'activity_types'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    default_co2 = db.Column(db.Numeric(8, 2))  # kg CO2 per unit
    unit = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    activities = db.relationship('Activity', backref='activity_type_ref', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'default_co2': float(self.default_co2) if self.default_co2 else None,
            'unit': self.unit,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<ActivityType {self.name}>'

class Activity(db.Model):
    __tablename__ = 'activities'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    activity_type_id = db.Column(db.Integer, db.ForeignKey('activity_types.id'))
    custom_name = db.Column(db.String(100))
    description = db.Column(db.Text)
    quantity = db.Column(db.Numeric(10, 2), default=1.0)
    co2_value = db.Column(db.Numeric(10, 2), nullable=False)  # kg CO2
    is_custom = db.Column(db.Boolean, default=False)
    activity_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_activity_name(self):
        """Get activity name - either from type or custom name"""
        if self.is_custom:
            return self.custom_name
        elif self.activity_type_ref:
            return self.activity_type_ref.name
        return "Unknown Activity"
    
    def calculate_co2(self, distance_km=None):
        """Calculate CO2 emissions for this activity"""
        if self.is_custom:
            return float(self.co2_value)
        
        if self.activity_type_ref and self.activity_type_ref.default_co2:
            base_co2 = float(self.activity_type_ref.default_co2)
            quantity = float(self.quantity) if self.quantity else 1.0
            
            # Special handling for transport activities
            if distance_km and self.activity_type_ref.name.lower() in ['commuting by car', 'public transport', 'air travel']:
                return base_co2 * distance_km * quantity
            else:
                return base_co2 * quantity
        
        return float(self.co2_value)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'activity_type_id': self.activity_type_id,
            'activity_name': self.get_activity_name(),
            'custom_name': self.custom_name,
            'description': self.description,
            'quantity': float(self.quantity) if self.quantity else 1.0,
            'co2_value': float(self.co2_value),
            'is_custom': self.is_custom,
            'activity_date': self.activity_date.isoformat() if self.activity_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<Activity {self.get_activity_name()} - {self.co2_value}kg CO2>'
