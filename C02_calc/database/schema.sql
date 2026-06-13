-- Carbon Footprint Calculator Database Schema
-- Using utf8mb4 charset for full Unicode support

CREATE DATABASE IF NOT EXISTS carbon_footprint_calculator 
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE carbon_footprint_calculator;

-- Users table for authentication and user data
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(80) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    accommodation_type ENUM('detached', 'semi_detached', 'terraced', 'flat', 'other') NOT NULL,
    occupants_count INT NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
);

-- Transport details table for vehicle information
CREATE TABLE IF NOT EXISTS transport (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    vehicle_registration VARCHAR(20) UNIQUE,
    make VARCHAR(100),
    model VARCHAR(100),
    fuel_type VARCHAR(50),
    co2_emissions DECIMAL(8,2), -- g/km
    is_default BOOLEAN DEFAULT FALSE,
    default_type ENUM('bus', 'cycle', 'walk', 'train') NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_vehicle_reg (vehicle_registration)
);

-- Activity types table for preset activities
CREATE TABLE IF NOT EXISTS activity_types (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    default_co2 DECIMAL(8,2), -- kg CO2 per unit
    unit VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User activities table
CREATE TABLE IF NOT EXISTS activities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    activity_type_id INT NULL, -- NULL for custom activities
    custom_name VARCHAR(100) NULL,
    description TEXT,
    quantity DECIMAL(10,2) DEFAULT 1.0,
    co2_value DECIMAL(10,2) NOT NULL, -- kg CO2
    is_custom BOOLEAN DEFAULT FALSE,
    activity_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (activity_type_id) REFERENCES activity_types(id),
    INDEX idx_user_date (user_id, activity_date)
);

-- Daily carbon footprint logs
CREATE TABLE IF NOT EXISTS daily_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    log_date DATE NOT NULL,
    total_co2 DECIMAL(10,2) NOT NULL DEFAULT 0.0,
    transport_co2 DECIMAL(10,2) NOT NULL DEFAULT 0.0,
    household_co2 DECIMAL(10,2) NOT NULL DEFAULT 0.0,
    activities_co2 DECIMAL(10,2) NOT NULL DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_date (user_id, log_date),
    INDEX idx_user_date (user_id, log_date)
);

-- Carbon intensity cache table
CREATE TABLE IF NOT EXISTS carbon_intensity_cache (
    id INT AUTO_INCREMENT PRIMARY KEY,
    intensity_date DATE NOT NULL UNIQUE,
    carbon_intensity DECIMAL(6,2) NOT NULL, -- gCO2/kWh
    fossil_fuel_percentage DECIMAL(5,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_date (intensity_date)
);

-- Insert default activity types
INSERT IGNORE INTO activity_types (name, description, default_co2, unit) VALUES
('Commuting by car', 'Daily commute using personal vehicle', 0.2, 'km'),
('Public transport', 'Bus, train, or other public transport', 0.08, 'km'),
('Electricity usage', 'Home electricity consumption', 0.233, 'kWh'), -- UK average
('Heating', 'Home heating (gas/oil)', 0.206, 'kWh'), -- UK average for gas
('Cooking', 'Meal preparation', 0.5, 'meal'),
('Shopping', 'Grocery shopping trip', 2.0, 'trip'),
('Air travel', 'Flight emissions', 0.115, 'km'), -- Short-haul flight average
('Waste disposal', 'Household waste', 0.5, 'kg'),
('Water usage', 'Domestic water consumption', 0.0003, 'liter'),
('Digital usage', 'Internet and device usage', 0.05, 'hour');

-- Insert initial carbon intensity data (example values)
INSERT IGNORE INTO carbon_intensity_cache (intensity_date, carbon_intensity, fossil_fuel_percentage) VALUES
(CURDATE(), 215.5, 42.3),
(DATE_SUB(CURDATE(), INTERVAL 1 DAY), 198.7, 38.1),
(DATE_SUB(CURDATE(), INTERVAL 2 DAY), 225.1, 45.2);
