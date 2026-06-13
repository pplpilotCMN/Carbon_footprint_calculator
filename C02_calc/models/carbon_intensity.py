from . import db
from datetime import datetime, date

class CarbonIntensityCache(db.Model):
    __tablename__ = 'carbon_intensity_cache'
    
    id = db.Column(db.Integer, primary_key=True)
    intensity_date = db.Column(db.Date, unique=True, nullable=False)
    carbon_intensity = db.Column(db.Numeric(6, 2), nullable=False)  # gCO2/kWh
    fossil_fuel_percentage = db.Column(db.Numeric(5, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_intensity_level(self):
        """Get carbon intensity level description"""
        intensity = float(self.carbon_intensity)
        
        if intensity < 100:
            return "Very Low"
        elif intensity < 200:
            return "Low"
        elif intensity < 300:
            return "Moderate"
        elif intensity < 400:
            return "High"
        else:
            return "Very High"
    
    def get_tips(self):
        """Get energy usage tips based on carbon intensity"""
        intensity = float(self.carbon_intensity)
        fossil_percent = float(self.fossil_fuel_percentage)
        
        tips = []
        
        if intensity < 150:
            tips.extend([
                "Great time to use high-energy appliances!",
                "Consider charging electric vehicles now",
                "Good time for laundry and dishwashing"
            ])
        elif intensity < 250:
            tips.extend([
                "Moderate carbon intensity - normal usage is fine",
                "Consider delaying non-essential high-energy tasks",
                "Good time for general household activities"
            ])
        else:
            tips.extend([
                "High carbon intensity - reduce energy usage if possible",
                "Avoid using high-energy appliances",
                "Consider using battery power if available",
                "Delay laundry, dishwashing, and charging tasks"
            ])
        
        if fossil_percent > 50:
            tips.append("High fossil fuel usage - consider reducing overall energy consumption")
        
        return tips
    
    def to_dict(self):
        return {
            'id': self.id,
            'intensity_date': self.intensity_date.isoformat() if self.intensity_date else None,
            'carbon_intensity': float(self.carbon_intensity),
            'fossil_fuel_percentage': float(self.fossil_fuel_percentage),
            'intensity_level': self.get_intensity_level(),
            'tips': self.get_tips(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def get_today_intensity(cls):
        """Get today's carbon intensity data"""
        today = date.today()
        return cls.query.filter_by(intensity_date=today).first()
    
    @classmethod
    def get_weekly_average(cls):
        """Get weekly average carbon intensity"""
        week_ago = date.today() - timedelta(days=7)
        result = db.session.query(
            db.func.avg(cls.carbon_intensity).label('avg_intensity'),
            db.func.avg(cls.fossil_fuel_percentage).label('avg_fossil')
        ).filter(cls.intensity_date >= week_ago).first()
        
        if result:
            return {
                'avg_intensity': float(result.avg_intensity) if result.avg_intensity else 0,
                'avg_fossil': float(result.avg_fossil) if result.avg_fossil else 0
            }
        return {'avg_intensity': 0, 'avg_fossil': 0}
    
    def __repr__(self):
        return f'<CarbonIntensityCache {self.intensity_date} - {self.carbon_intensity}g/kWh>'
