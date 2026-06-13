from . import db
from datetime import datetime, date

class DailyLog(db.Model):
    __tablename__ = 'daily_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    log_date = db.Column(db.Date, nullable=False)
    total_co2 = db.Column(db.Numeric(10, 2), default=0.0, nullable=False)
    transport_co2 = db.Column(db.Numeric(10, 2), default=0.0, nullable=False)
    household_co2 = db.Column(db.Numeric(10, 2), default=0.0, nullable=False)
    activities_co2 = db.Column(db.Numeric(10, 2), default=0.0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'log_date', name='unique_user_date'),
    )
    
    def update_totals(self, transport_co2=None, activities_co2=None, household_co2=None):
        """Update CO2 totals for this daily log"""
        if transport_co2 is not None:
            self.transport_co2 = transport_co2
        if activities_co2 is not None:
            self.activities_co2 = activities_co2
        if household_co2 is not None:
            self.household_co2 = household_co2
        
        self.total_co2 = float(self.transport_co2 or 0) + float(self.activities_co2 or 0) + float(self.household_co2 or 0)
        self.updated_at = datetime.utcnow()
    
    def get_co2_breakdown_percentage(self):
        """Get CO2 breakdown as percentages"""
        total = float(self.total_co2)
        if total == 0:
            return {
                'transport': 0,
                'activities': 0,
                'household': 0
            }
        
        return {
            'transport': round((float(self.transport_co2) / total) * 100, 1),
            'activities': round((float(self.activities_co2) / total) * 100, 1),
            'household': round((float(self.household_co2) / total) * 100, 1)
        }
    
    def to_dict(self):
        breakdown = self.get_co2_breakdown_percentage()
        return {
            'id': self.id,
            'user_id': self.user_id,
            'log_date': self.log_date.isoformat() if self.log_date else None,
            'total_co2': float(self.total_co2),
            'transport_co2': float(self.transport_co2),
            'household_co2': float(self.household_co2),
            'activities_co2': float(self.activities_co2),
            'breakdown_percentage': breakdown,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def get_or_create(cls, user_id, log_date):
        """Get existing daily log or create a new one"""
        if isinstance(log_date, str):
            log_date = date.fromisoformat(log_date)
        
        daily_log = cls.query.filter_by(user_id=user_id, log_date=log_date).first()
        
        if not daily_log:
            daily_log = cls(user_id=user_id, log_date=log_date)
            db.session.add(daily_log)
            db.session.commit()
        
        return daily_log
    
    def __repr__(self):
        return f'<DailyLog {self.log_date} - {self.total_co2}kg CO2>'
