from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    accommodation_type = db.Column(db.Enum('detached', 'semi_detached', 'terraced', 'flat', 'other'), nullable=False)
    occupants_count = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    activities = db.relationship('Activity', backref='user', lazy=True, cascade='all, delete-orphan')
    transport = db.relationship('Transport', backref='user', lazy=True, cascade='all, delete-orphan')
    daily_logs = db.relationship('DailyLog', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Set password hash using bcrypt"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against stored hash"""
        return check_password_hash(self.password_hash, password)
    
    def get_daily_household_co2(self):
        """Calculate daily household CO2 contribution per person"""
        from config import Config
        annual_co2 = Config.ACCOMMODATION_EMISSIONS.get(self.accommodation_type, 3000)
        per_person_co2 = annual_co2 / self.occupants_count
        daily_co2 = per_person_co2 / 365
        return round(daily_co2, 2)
    
    def to_dict(self):
        """Convert user object to dictionary for JSON serialisation"""
        return {
            'id': self.id,
            'username': self.username,
            'accommodation_type': self.accommodation_type,
            'occupants_count': self.occupants_count,
            'daily_household_co2': self.get_daily_household_co2(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<User {self.username}>'
