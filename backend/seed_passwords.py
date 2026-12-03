
from database import get_connection
from pwdlib import PasswordHash
from getpass import getpass

password_hasher = PasswordHash.recommended()

emails = [
    "admin@example.com",
    "meena@example.com",
    "arjun@example.com",
    "ravi@example.com",
    "priya@example.com"
]

password = getpass("Enter a demo password: ")

if len(password) < 12:
    raise ValueError("Password must contain at least 12 characters")

conn = get_connection()
cursor = conn.cursor()

try:
    for email in emails:
        hashed_password = password_hasher.hash(password)

        cursor.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE email = %s
            """,
            (hashed_password, email)
        )

        print(f"{email}: {cursor.rowcount} account updated")

    conn.commit()
    print("Password setup completed successfully!")

except Exception:
    conn.rollback()
    raise

finally:
    cursor.close()
    conn.close()
