# seed.py
import os
import sys
from getpass import getpass
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# This allows the script to find the 'app' module when run from the root directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from app.models.user_model import User, UserRole, Base
from app.models.all_models import *  # Import all models to ensure they're loaded
from app.services.auth_service import get_password_hash

def seed_database():
    """
    Creates the first Admin user by prompting for their details.
    """
    load_dotenv()
    DATABASE_URL = os.getenv("DATABASE_URL")
    
    if not DATABASE_URL:
        print("[-] ERROR: DATABASE_URL environment variable not set.")
        print("[-] Please ensure your .env file is configured or the variable is exported.")
        return

    print("[*] Connecting to database...")
    try:
        engine = create_engine(DATABASE_URL)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        print("[+] Connection successful.")
    except Exception as e:
        print(f"[-] Database connection failed: {e}")
        return

    try:
        # --- Check if an Admin already exists ---
        # Note: Using UserRole.admin enum as per your current model
        existing_admin = db.query(User).filter(User.role == UserRole.admin).first()
        if existing_admin:
            print(f"[!] Admin user '{existing_admin.email}' already exists. Aborting.")
            return

        print("\n--- Creating First Admin User ---")
        first_name = "Aayush"
        last_name = "Gupta"
        email = "aayush@aplussacademy.com"
        phone_number = "7838145235"
        password = getpass("Enter Admin's Password: ")
        password_confirm = getpass("Confirm Password: ")

        if not all([first_name, last_name, email, password]):
            print("\n[-] All fields are required. Aborting.")
            return

        if password != password_confirm:
            print("\n[-] Passwords do not match. Aborting.")
            return

        print("\n[*] Creating admin user record...")
        
        # Using the get_password_hash function from your auth_service
        hashed_password = get_password_hash(password)
        
        admin_user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone_number=phone_number,
            hashed_password=hashed_password, # Matched to your current model
            role=UserRole.admin,             # Matched to your current model
        )
        db.add(admin_user)
        db.commit()

        print("\n[SUCCESS] First Admin user created successfully!")
        print(f"    Name: {admin_user.first_name} {admin_user.last_name}")
        print(f"    Email: {admin_user.email}")
        print("\nYou can now log in.")

    except Exception as e:
        print(f"\n[-] An error occurred: {e}")
        db.rollback()
    finally:
        print("[*] Closing database connection.")
        db.close()

if __name__ == "__main__":
    seed_database()