
import os
import mysql.connector
from dotenv import load_dotenv
from pathlib import Path

# Load .env from the backend folder
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def get_connection():

    config = {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT", "4000")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("DB_NAME"),
        "connection_timeout": 15
    }

    # TiDB SSL configuration
    ca_path = os.getenv("DB_SSL_CA")

    if ca_path:
        ca_path = Path(ca_path)
        if not ca_path.is_absolute():
            ca_path = BASE_DIR / ca_path

        config["ssl_ca"] = str(ca_path)
        config["ssl_verify_cert"] = True
        config["ssl_verify_identity"] = True

    return mysql.connector.connect(**config)


def test_connection():

    try:
        conn = get_connection()

        cursor = conn.cursor()
        cursor.execute("SELECT DATABASE()")

        result = cursor.fetchone()

        print("Database connected successfully!")
        print("Connected database:", result[0])

        cursor.close()
        conn.close()

        return True

    except mysql.connector.Error as error:
        print("Database connection failed:", error)
        return False

