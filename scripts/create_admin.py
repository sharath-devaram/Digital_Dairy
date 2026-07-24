"""
Run this ONCE to create your admin account.

    docker exec -it <container> python -m scripts.create_admin

There is intentionally NO public API endpoint to create an admin account -
this must be run with direct access to the server/container, so a stranger
can never register themselves as admin over the network.
"""
import getpass
import sys

sys.path.insert(0, ".")

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Admin  # noqa: E402
from app.security import hash_password  # noqa: E402


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Admin).first():
            print("An admin already exists. Refusing to create a second one.")
            print("Use scripts/reset_admin_password.py if you need to recover access.")
            return

        username = input("Choose admin username: ").strip()
        if len(username) < 3:
            print("Username too short.")
            return

        password = getpass.getpass("Choose admin password (min 8 chars): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords did not match.")
            return
        if len(password) < 8:
            print("Password too short.")
            return

        admin = Admin(username=username, hashed_password=hash_password(password))
        db.add(admin)
        db.commit()
        print(f"Admin '{username}' created successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
