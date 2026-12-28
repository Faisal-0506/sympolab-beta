import getpass
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine
from app.models import AdminUser

def main() -> None:
    Base.metadata.create_all(bind=engine)
    email = input("Admin email: ").strip().lower()
    full_name = input("Admin full name: ").strip()
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if not email or not full_name:
        raise SystemExit("Email and full name are required.")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters.")
    if password != confirm:
        raise SystemExit("Passwords do not match.")
    db = SessionLocal()
    try:
        if db.query(AdminUser).filter(AdminUser.email == email).first():
            raise SystemExit("An admin with this email already exists.")
        db.add(AdminUser(email=email, full_name=full_name, password_hash=hash_password(password), is_active=True))
        db.commit()
        print(f"Admin account created for {email}.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
