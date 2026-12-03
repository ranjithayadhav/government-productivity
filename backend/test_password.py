
from database import get_connection
from pwdlib import PasswordHash
from getpass import getpass

conn = get_connection()
cursor = conn.cursor(dictionary=True)

cursor.execute(
    "SELECT email, password_hash, is_active "
    "FROM users WHERE email = %s",
    ("admin@example.com",)
)

user = cursor.fetchone()

if user:
    print("Account found:", user["email"])
    print("Account active:", user["is_active"])

    password = getpass("Enter your demo password: ")

    hasher = PasswordHash.recommended()

    result = hasher.verify(
        password,
        user["password_hash"]
    )

    print("Password matches:", result)

else:
    print("Account not found")

cursor.close()
conn.close()
