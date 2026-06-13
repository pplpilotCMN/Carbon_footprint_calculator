#!/usr/bin/env python3
"""
Database initialisation script for Carbon Footprint Calculator
Creates the database and tables if they don't exist
"""

import mysql.connector
from mysql.connector import Error
import os
from config import Config

def init_database():
    """Initialise the database by creating it and all required tables"""
    try:
        # First connect without specifying database to create it
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Create database if it doesn't exist
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DB} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"Database '{Config.MYSQL_DB}' created or already exists")
            
            # Use the database
            cursor.execute(f"USE {Config.MYSQL_DB}")
            
            # Read and execute schema SQL
            schema_file = os.path.join(os.path.dirname(__file__), 'schema.sql')
            with open(schema_file, 'r') as file:
                schema_sql = file.read()
            
            # Split into individual statements and execute
            statements = schema_sql.split(';')
            for statement in statements:
                if statement.strip():
                    try:
                        cursor.execute(statement)
                    except Error as e:
                        if "already exists" not in str(e).lower():
                            print(f"Warning: {e}")
            
            connection.commit()
            print("Database schema created successfully")
            
    except Error as e:
        print(f"Error while connecting to MySQL: {e}")
        return False
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("MySQL connection closed")
    
    return True

def test_connection():
    """Test database connection"""
    try:
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB
        )
        
        if connection.is_connected():
            print("Database connection test successful")
            return True
            
    except Error as e:
        print(f"Database connection test failed: {e}")
        return False
    finally:
        if 'connection' in locals() and connection.is_connected():
            connection.close()

if __name__ == "__main__":
    print("Initialising Carbon Footprint Calculator Database...")
    
    if init_database():
        print("Database initialisation completed successfully!")
        
        # Test the connection
        test_connection()
    else:
        print("Database initialisation failed!")
        print("Please check your MySQL server is running and credentials are correct.")
