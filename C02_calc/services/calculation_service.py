"""
Calculation service for CO2 emissions and footprint calculations
"""

from datetime import date, datetime, timedelta
from models import DailyLog, Activity, Transport, db
from services.dvla_service import DVLAService

class CalculationService:
    @staticmethod
    def calculate_daily_footprint(user_id, target_date=None):
        """Calculate total daily carbon footprint for a user"""
        if not target_date:
            target_date = date.today()
        
        # Get or create daily log
        daily_log = DailyLog.get_or_create(user_id, target_date)
        
        # Calculate household CO2 (from user accommodation)
        from models import User
        user = User.query.get(user_id)
        household_co2 = user.get_daily_household_co2() if user else 0
        
        # Calculate transport CO2
        transport_co2 = CalculationService._calculate_daily_transport_co2(user_id, target_date)
        
        # Calculate activities CO2
        activities_co2 = CalculationService._calculate_daily_activities_co2(user_id, target_date)
        
        # Update daily log
        daily_log.update_totals(
            transport_co2=transport_co2,
            activities_co2=activities_co2,
            household_co2=household_co2
        )
        
        try:
            db.session.commit()
            return daily_log.to_dict()
        except Exception as e:
            db.session.rollback()
            return None
    
    @staticmethod
    def _calculate_daily_transport_co2(user_id, target_date):
        """Calculate daily transport CO2 emissions"""
        # This would typically come from user's transport activities
        # For now, we'll return 0 and implement this when we have activity tracking
        return 0.0
    
    @staticmethod
    def _calculate_daily_activities_co2(user_id, target_date):
        """Calculate daily activities CO2 emissions"""
        activities = Activity.query.filter_by(
            user_id=user_id,
            activity_date=target_date
        ).all()
        
        total_co2 = 0.0
        for activity in activities:
            total_co2 += float(activity.co2_value)
        
        return round(total_co2, 2)
    
    @staticmethod
    def calculate_transport_emissions(transport_data, distance, is_miles=False):
        """Calculate transport emissions for a journey"""
        if transport_data.get('is_default', False):
            return DVLAService.get_default_transport_emissions(
                transport_data['default_type'],
                distance,
                is_miles
            )
        else:
            return DVLAService.calculate_journey_emissions(
                transport_data['co2_emissions'],
                distance,
                is_miles
            )
    
    @staticmethod
    def get_weekly_summary(user_id):
        """Get weekly CO2 summary for a user"""
        week_ago = date.today() - timedelta(days=7)
        
        daily_logs = DailyLog.query.filter(
            DailyLog.user_id == user_id,
            DailyLog.log_date >= week_ago
        ).order_by(DailyLog.log_date.asc()).all()
        
        summary = {
            'total_co2': 0.0,
            'average_daily_co2': 0.0,
            'transport_co2': 0.0,
            'household_co2': 0.0,
            'activities_co2': 0.0,
            'days': []
        }
        
        for log in daily_logs:
            summary['total_co2'] += float(log.total_co2)
            summary['transport_co2'] += float(log.transport_co2)
            summary['household_co2'] += float(log.household_co2)
            summary['activities_co2'] += float(log.activities_co2)
            
            summary['days'].append({
                'date': log.log_date.isoformat(),
                'total_co2': float(log.total_co2),
                'breakdown': log.get_co2_breakdown_percentage()
            })
        
        if daily_logs:
            summary['average_daily_co2'] = summary['total_co2'] / len(daily_logs)
        
        return summary
    
    @staticmethod
    def get_monthly_summary(user_id):
        """Get monthly CO2 summary for a user"""
        month_ago = date.today() - timedelta(days=30)
        
        daily_logs = DailyLog.query.filter(
            DailyLog.user_id == user_id,
            DailyLog.log_date >= month_ago
        ).order_by(DailyLog.log_date.asc()).all()
        
        summary = {
            'total_co2': 0.0,
            'average_daily_co2': 0.0,
            'transport_co2': 0.0,
            'household_co2': 0.0,
            'activities_co2': 0.0,
            'days': len(daily_logs)
        }
        
        for log in daily_logs:
            summary['total_co2'] += float(log.total_co2)
            summary['transport_co2'] += float(log.transport_co2)
            summary['household_co2'] += float(log.household_co2)
            summary['activities_co2'] += float(log.activities_co2)
        
        if daily_logs:
            summary['average_daily_co2'] = summary['total_co2'] / len(daily_logs)
        
        return summary
    
    @staticmethod
    def get_monthly_activity_breakdown(user_id):
        """Get monthly activity breakdown for pie chart"""
        month_ago = date.today() - timedelta(days=30)
        
        # Get activity logs for the current month and group by activity type
        from models import Activity
        activity_logs = Activity.query.filter(
            Activity.user_id == user_id,
            Activity.activity_date >= month_ago
        ).all()
        
        # Debug: Print what we found
        print(f"Found {len(activity_logs)} activities for user {user_id} in the last month")
        for activity in activity_logs:
            print(f"Activity: {activity.get_activity_name()}, CO2: {activity.co2_value}, Date: {activity.activity_date}")
        
        # Group activities by type and calculate totals
        breakdown = {}
        
        for activity in activity_logs:
            # Get activity name using the model's method
            category = activity.get_activity_name()
                
            # Initialize category if it doesn't exist
            if category not in breakdown:
                breakdown[category] = 0.0
            
            breakdown[category] += float(activity.co2_value)
        
        # If no activity logs found, return empty breakdown
        if not breakdown:
            print("No activities found for monthly breakdown")
            return {
                'breakdown': [],
                'total_co2': 0,
                'month': date.today().strftime('%B %Y')
            }
        
        print(f"Breakdown: {breakdown}")
        
        # Convert to list format for D3.js
        total_co2 = sum(breakdown.values())
        result = []
        
        # Define colors for each category
        colors = {
            'Transport': '#4CAF50',
            'Household': '#2196F3',
            'Food': '#FF9800',
            'Shopping': '#FF5722',
            'Other': '#9C27B0',
            'Car (petrol)': '#4CAF50',
            'Car (diesel)': '#45a049',
            'Bus': '#8BC34A',
            'Train': '#CDDC39',
            'Bicycle': '#FFEB3B',
            'Walking': '#FFC107',
            'Electricity usage': '#2196F3',
            'Natural gas heating': '#03A9F4',
            'Heating oil': '#00BCD4',
            'Beef consumption': '#FF5722',
            'Chicken consumption': '#FF9800',
            'Vegetables': '#FFC107',
            'Dairy products': '#FFEB3B',
            'New clothing': '#9C27B0',
            'Electronics': '#673AB7',
            'Plastic products': '#3F51B5',
            'Air travel (short haul)': '#E91E63',
            'Air travel (long haul)': '#AD1457',
            'Waste disposal': '#795548'
        }
        
        for category, co2_kg in breakdown.items():
            # Include all categories, even those with 0 CO2, to show all activities
            percentage = (co2_kg / total_co2) * 100 if total_co2 > 0 else 0
            result.append({
                'category': category,
                'co2_kg': round(co2_kg, 2),
                'percentage': round(percentage, 1),
                'color': colors.get(category, '#9C27B0')
            })
        
        return {
            'breakdown': result,
            'total_co2': round(total_co2, 2),
            'month': date.today().strftime('%B %Y')
        }
    
    @staticmethod
    def get_emissions_comparison(user_co2):
        """Compare user's emissions to UK averages"""
        # UK average daily CO2 per person (approx 15-20 kg)
        uk_average = 17.5  # kg CO2 per day
        
        comparison = {
            'user_co2': user_co2,
            'uk_average': uk_average,
            'difference': user_co2 - uk_average,
            'percentage_difference': ((user_co2 - uk_average) / uk_average) * 100 if uk_average else 0
        }
        
        if comparison['difference'] < 0:
            comparison['status'] = 'below_average'
            comparison['message'] = f'You are {abs(comparison["difference"]):.1f}kg below UK average!'
        else:
            comparison['status'] = 'above_average'
            comparison['message'] = f'You are {comparison["difference"]:.1f}kg above UK average'
        
        return comparison
    
    @staticmethod
    def get_carbon_savings_tips(user_co2, breakdown):
        """Get personalised carbon savings tips"""
        tips = []
        
        # Transportation tips
        if breakdown.get('transport', 0) > 40:
            tips.extend([
                "Consider using public transport more often",
                "Try cycling or walking for short journeys",
                "Combine errands to reduce multiple trips",
                "Consider carpooling with colleagues"
            ])
        
        # Household tips
        if breakdown.get('household', 0) > 35:
            tips.extend([
                "Lower your thermostat by 1°C",
                "Use energy-efficient appliances",
                "Improve home insulation",
                "Switch to LED lighting"
            ])
        
        # General tips based on overall emissions
        if user_co2 > 20:
            tips.extend([
                "Reduce meat consumption - try plant-based meals",
                "Buy local and seasonal produce",
                "Reduce food waste by planning meals",
                "Use reusable containers and bags"
            ])
        elif user_co2 < 10:
            tips.append("Great job! You're maintaining a low carbon footprint")
        
        return tips[:5]  # Return top 5 most relevant tips
