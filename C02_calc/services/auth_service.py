"""
Authentication service for user management
"""

from flask import flash
from flask_login import login_user, logout_user, current_user
from models import User, db

class AuthService:
    @staticmethod
    def register_user(username, password, accommodation_type, occupants_count):
        """Register a new user"""
        # Check if user already exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return None
        
        # Create new user
        user = User(
            username=username,
            accommodation_type=accommodation_type,
            occupants_count=occupants_count
        )
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash('Registration successful! Please log in.', 'success')
            return user
        except Exception as e:
            db.session.rollback()
            flash('Registration failed. Please try again.', 'error')
            return None
    
    @staticmethod
    def login_user(username, password):
        """Authenticate and login user"""
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Login successful!', 'success')
            return user
        else:
            flash('Invalid username or password', 'error')
            return None
    
    @staticmethod
    def logout_user():
        """Logout current user"""
        logout_user()
        flash('You have been logged out', 'info')
    
    @staticmethod
    def update_user_profile(user_id, accommodation_type=None, occupants_count=None):
        """Update user profile information"""
        user = User.query.get(user_id)
        
        if not user:
            return None
        
        if accommodation_type:
            user.accommodation_type = accommodation_type
        if occupants_count:
            user.occupants_count = occupants_count
        
        try:
            db.session.commit()
            flash('Profile updated successfully', 'success')
            return user
        except Exception as e:
            db.session.rollback()
            flash('Failed to update profile', 'error')
            return None
    
    @staticmethod
    def delete_user_account(user_id):
        """Delete user account and all associated data (GDPR compliance)"""
        user = User.query.get(user_id)
        
        if not user:
            return False
        
        try:
            # All associated data will be deleted due to CASCADE constraints
            db.session.delete(user)
            db.session.commit()
            flash('Account and all data have been permanently deleted', 'info')
            return True
        except Exception as e:
            db.session.rollback()
            flash('Failed to delete account', 'error')
            return False
    
    @staticmethod
    def get_current_user_data():
        """Get current user data for dashboard"""
        if not current_user.is_authenticated:
            return None
        
        return {
            'user': current_user.to_dict(),
            'daily_household_co2': current_user.get_daily_household_co2(),
            'total_activities': len(current_user.activities),
            'has_transport': len(current_user.transport) > 0
        }
