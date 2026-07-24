"""
Break-glass recovery: run this if you're ever locked out.
Requires direct server/container access (not exposed over HTTP), so a
leaked password alone can never be used to take over the account remotely.

    docker exec -it <container> python -m scripts.reset_admin_password
"""
import getpass
import sys

sys.path.insert(0, ".")

from app.database import SessionLocal  # noqa: E402
from app.models import Admin  # noqa: E402
from app.security import hash_password  # noqa: E402


def main():
    db = SessionLocal()
    try:
        admin = db.query(Admin).first()
        if admin is None:
            print("No admin exists yet. Run scripts/create_admin.py instead.")
            return

        print(f"Resetting password for admin: {admin.username}")
        password = getpass.getpass("New password (min 8 chars): ")
        confirm = getpass.getpass("Confirm new password: ")
        if password != confirm:
            print("Passwords did not match.")
            return
        if len(password) < 8:
            print("Password too short.")
            return

        admin.hashed_password = hash_password(password)
        db.commit()
        print("Password reset successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
