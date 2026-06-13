"""
Carbon Footprint Calculator - Main Flask Application
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, login_required, current_user
from config import Config
from models import db, User, Activity, ActivityType, Transport, DailyLog, CarbonIntensityCache
from services.auth_service import AuthService
from services.dvla_service import DVLAService
from services.carbon_service import CarbonIntensityService
from services.calculation_service import CalculationService
from datetime import datetime, date
import os

def create_app():
    """Create and configure the Flask application"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    
    # Setup login manager
    login_manager = LoginManager()
    login_manager.login_view = 'login'
    login_manager.init_app(app)
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Create database tables if they don't exist
    with app.app_context():
        db.create_all()
    
    # Routes
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        return render_template('index.html')
    
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')
            accommodation_type = request.form.get('accommodation_type')
            occupants_count = int(request.form.get('occupants_count', 1))
            
            if password != confirm_password:
                flash('Passwords do not match', 'error')
                return render_template('register.html')
            
            user = AuthService.register_user(username, password, accommodation_type, occupants_count)
            if user:
                return redirect(url_for('login'))
        
        return render_template('register.html')
    
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            
            user = AuthService.login_user(username, password)
            if user:
                return redirect(url_for('dashboard'))
        
        return render_template('login.html')
    
    @app.route('/logout')
    @login_required
    def logout():
        AuthService.logout_user()
        return redirect(url_for('index'))
    
    @app.route('/dashboard')
    @login_required
    def dashboard():
        # Calculate today's footprint
        today_footprint = CalculationService.calculate_daily_footprint(current_user.id)
        
        # Calculate breakdown percentages for the dashboard chart
        if today_footprint and today_footprint.get('total_co2', 0) > 0:
            total = today_footprint['total_co2']
            today_footprint['breakdown_percentages'] = {
                'household': (today_footprint['household_co2'] / total) * 100,
                'activities': (today_footprint['activities_co2'] / total) * 100,
                'transport': (today_footprint['transport_co2'] / total) * 100
            }
        else:
            today_footprint = None
        
        # Get carbon intensity data
        carbon_intensity = CarbonIntensityService.get_cached_intensity()
        
        # Get weekly summary
        weekly_summary = CalculationService.get_weekly_summary(current_user.id)
        
        return render_template('dashboard.html',
                             user=current_user,
                             today_footprint=today_footprint,
                             carbon_intensity=carbon_intensity,
                             weekly_summary=weekly_summary)
    
    @app.route('/transport', methods=['GET', 'POST'])
    @login_required
    def transport():
        if request.method == 'POST':
            if 'lookup_vehicle' in request.form:
                registration = request.form.get('registration_number')
                vehicle_data = DVLAService.lookup_vehicle(registration)
                
                if vehicle_data:
                    # Check if vehicle already exists for this user
                    existing_vehicle_for_user = Transport.query.filter_by(
                        user_id=current_user.id,
                        vehicle_registration=vehicle_data['registration_number']
                    ).first()
                    
                    if existing_vehicle_for_user:
                        flash('This vehicle is already in your transport list!', 'warning')
                    else:
                        # Check if vehicle exists for any user (due to unique constraint)
                        existing_vehicle_anywhere = Transport.query.filter_by(
                            vehicle_registration=vehicle_data['registration_number']
                        ).first()
                        
                        if existing_vehicle_anywhere:
                            flash('This vehicle registration already exists in the system and cannot be added again.', 'error')
                        else:
                            # Save vehicle to user's transport
                            transport = Transport(
                                user_id=current_user.id,
                                vehicle_registration=vehicle_data['registration_number'],
                                make=vehicle_data['make'],
                                model=vehicle_data['model'],
                                fuel_type=vehicle_data['fuel_type'],
                                co2_emissions=vehicle_data['co2_emissions']
                            )
                            db.session.add(transport)
                            try:
                                db.session.commit()
                                flash('Vehicle saved successfully!', 'success')
                            except Exception as e:
                                db.session.rollback()
                                flash('Error saving vehicle. This vehicle may already exist in the system.', 'error')
                                # Log the error for debugging
                                print(f"Error saving vehicle: {e}")
            
            elif 'add_default' in request.form:
                default_type = request.form.get('default_type')
                transport = Transport(
                    user_id=current_user.id,
                    is_default=True,
                    default_type=default_type
                )
                db.session.add(transport)
                db.session.commit()
                flash(f'{default_type.capitalize()} transport added!', 'success')
            
            elif 'delete_vehicle' in request.form:
                vehicle_id = request.form.get('vehicle_id')
                vehicle = Transport.query.filter_by(id=vehicle_id, user_id=current_user.id).first()
                
                if vehicle:
                    db.session.delete(vehicle)
                    db.session.commit()
                    flash('Vehicle removed successfully!', 'success')
                else:
                    flash('Vehicle not found or you do not have permission to delete it.', 'error')
        
        user_transport = Transport.query.filter_by(user_id=current_user.id).all()
        return render_template('transport.html', transport=user_transport)
    
    @app.route('/activities')
    @login_required
    def activities():
        # Get activity types for dropdown
        activity_types = ActivityType.query.all()
        user_activities = Activity.query.filter_by(user_id=current_user.id).order_by(Activity.activity_date.desc()).all()
        
        return render_template('activities.html',
                             activity_types=activity_types,
                             activities=user_activities)
    
    @app.route('/add_activity', methods=['POST'])
    @login_required
    def add_activity():
        activity_type_id = request.form.get('activity_type_id')
        custom_name = request.form.get('custom_name')
        description = request.form.get('description')
        quantity = float(request.form.get('quantity', 1))
        co2_value_str = request.form.get('co2_value', '0')
        co2_value = float(co2_value_str) if co2_value_str else 0.0
        activity_date = request.form.get('activity_date', date.today().isoformat())
        
        # Handle empty activity date
        if not activity_date:
            activity_date = date.today().isoformat()
        
        if activity_type_id and activity_type_id != 'custom':
            # Use preset activity
            activity_type = ActivityType.query.get(activity_type_id)
            if activity_type:
                co2_value = float(activity_type.default_co2) * quantity
                is_custom = False
            else:
                flash('Invalid activity type', 'error')
                return redirect(url_for('activities'))
        else:
            # Custom activity
            if not custom_name:
                flash('Custom activity requires a name', 'error')
                return redirect(url_for('activities'))
            is_custom = True
            activity_type_id = None
        
        activity = Activity(
            user_id=current_user.id,
            activity_type_id=activity_type_id,
            custom_name=custom_name if is_custom else None,
            description=description,
            quantity=quantity,
            co2_value=co2_value,
            is_custom=is_custom,
            activity_date=datetime.fromisoformat(activity_date).date()
        )
        
        db.session.add(activity)
        db.session.commit()
        
        # Recalculate daily footprint
        CalculationService.calculate_daily_footprint(current_user.id, activity_date)
        
        flash('Activity added successfully!', 'success')
        return redirect(url_for('activities'))
    
    @app.route('/delete_activity/<int:activity_id>', methods=['POST'])
    @login_required
    def delete_activity(activity_id):
        activity = Activity.query.filter_by(id=activity_id, user_id=current_user.id).first()
        
        if not activity:
            flash('Activity not found or you do not have permission to delete it.', 'error')
            return redirect(url_for('activities'))
        
        activity_date = activity.activity_date
        db.session.delete(activity)
        db.session.commit()
        
        # Recalculate daily footprint after deletion
        CalculationService.calculate_daily_footprint(current_user.id, activity_date)
        
        flash('Activity deleted successfully!', 'success')
        return redirect(url_for('activities'))
    
    @app.route('/edit_activity/<int:activity_id>', methods=['POST'])
    @login_required
    def edit_activity(activity_id):
        activity = Activity.query.filter_by(id=activity_id, user_id=current_user.id).first()
        
        if not activity:
            flash('Activity not found or you do not have permission to edit it.', 'error')
            return redirect(url_for('activities'))
        
        activity_type_id = request.form.get('activity_type_id')
        custom_name = request.form.get('custom_name')
        description = request.form.get('description')
        quantity = float(request.form.get('quantity', 1))
        co2_value_str = request.form.get('co2_value', '0')
        co2_value = float(co2_value_str) if co2_value_str else 0.0
        activity_date = request.form.get('activity_date', date.today().isoformat())
        
        # Handle empty activity date
        if not activity_date:
            activity_date = date.today().isoformat()
        
        old_date = activity.activity_date
        
        if activity_type_id and activity_type_id != 'custom':
            # Use preset activity
            activity_type = ActivityType.query.get(activity_type_id)
            if activity_type:
                co2_value = float(activity_type.default_co2) * quantity
                activity.activity_type_id = activity_type_id
                activity.custom_name = None
                activity.is_custom = False
            else:
                flash('Invalid activity type', 'error')
                return redirect(url_for('activities'))
        else:
            # Custom activity
            if not custom_name:
                flash('Custom activity requires a name', 'error')
                return redirect(url_for('activities'))
            activity.activity_type_id = None
            activity.custom_name = custom_name
            activity.is_custom = True
        
        activity.description = description
        activity.quantity = quantity
        activity.co2_value = co2_value
        activity.activity_date = datetime.fromisoformat(activity_date).date()
        
        db.session.commit()
        
        # Recalculate daily footprints for both old and new dates
        CalculationService.calculate_daily_footprint(current_user.id, old_date)
        CalculationService.calculate_daily_footprint(current_user.id, activity_date)
        
        flash('Activity updated successfully!', 'success')
        return redirect(url_for('activities'))
    
    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        if request.method == 'POST':
            accommodation_type = request.form.get('accommodation_type')
            occupants_count = int(request.form.get('occupants_count', 1))
            
            user = AuthService.update_user_profile(current_user.id, accommodation_type, occupants_count)
            if user:
                # Recalculate all daily logs for new household emissions
                daily_logs = DailyLog.query.filter_by(user_id=current_user.id).all()
                for log in daily_logs:
                    CalculationService.calculate_daily_footprint(current_user.id, log.log_date)
                
                return redirect(url_for('profile'))
        
        return render_template('profile.html', user=current_user)
    
    @app.route('/delete_account', methods=['POST'])
    @login_required
    def delete_account():
        if AuthService.delete_user_account(current_user.id):
            return redirect(url_for('index'))
        return redirect(url_for('profile'))
    
    @app.route('/visualizations')
    @login_required
    def visualizations():
        weekly_summary = CalculationService.get_weekly_summary(current_user.id)
        monthly_summary = CalculationService.get_monthly_summary(current_user.id)
        
        return render_template('visualizations.html',
                             weekly_summary=weekly_summary,
                             monthly_summary=monthly_summary)
    
    # API endpoints
    @app.route('/api/carbon_intensity')
    def api_carbon_intensity():
        intensity_data = CarbonIntensityService.get_cached_intensity()
        return jsonify(intensity_data)
    
    @app.route('/api/daily_footprint')
    @login_required
    def api_daily_footprint():
        target_date = request.args.get('date', date.today().isoformat())
        footprint = CalculationService.calculate_daily_footprint(current_user.id, target_date)
        return jsonify(footprint)
    
    @app.route('/api/weekly_summary')
    @login_required
    def api_weekly_summary():
        summary = CalculationService.get_weekly_summary(current_user.id)
        return jsonify(summary)
    
    @app.route('/api/monthly_activity_breakdown')
    @login_required
    def api_monthly_activity_breakdown():
        breakdown = CalculationService.get_monthly_activity_breakdown(current_user.id)
        return jsonify(breakdown)
    
    @app.route('/api/activity/<int:activity_id>')
    @login_required
    def api_activity(activity_id):
        activity = Activity.query.filter_by(id=activity_id, user_id=current_user.id).first()
        
        if not activity:
            return jsonify({'error': 'Activity not found'}), 404
        
        return jsonify({
            'id': activity.id,
            'activity_type_id': activity.activity_type_id,
            'custom_name': activity.custom_name,
            'description': activity.description,
            'quantity': activity.quantity,
            'co2_value': activity.co2_value,
            'is_custom': activity.is_custom,
            'activity_date': activity.activity_date.isoformat()
        })
    
    @app.route('/edit_activity_form/<int:activity_id>')
    @login_required
    def edit_activity_form(activity_id):
        activity = Activity.query.filter_by(id=activity_id, user_id=current_user.id).first()
        
        if not activity:
            flash('Activity not found or you do not have permission to edit it.', 'error')
            return redirect(url_for('activities'))
        
        activity_types = ActivityType.query.all()
        
        return render_template('edit_activity.html',
                             activity=activity,
                             activity_types=activity_types)
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
