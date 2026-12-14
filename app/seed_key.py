import hashlib
import os
import secrets

import psycopg
from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    database_url = os.environ["DATABASE_URL"]

    raw_key = f"gw_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            """
            INSERT INTO api_keys (name, key_hash)
            VALUES (%s, %s)
            ON CONFLICT (name) DO NOTHING
            RETURNING id
            """,
            ("local-dev", key_hash),
        ).fetchone()

    if row is None:
        print("The local-dev key already exists.")
        return

    print(f"Created gateway key with ID {row[0]}. Save this key privately:")
    print(raw_key)


if __name__ == "__main__":
    main()