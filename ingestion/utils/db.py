"""
Veritabanı bağlantı yardımcısı.
SQLAlchemy engine ve psycopg2 bağlantısı sağlar.
"""
import os
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

load_dotenv()

logger = logging.getLogger(__name__)


def get_connection_string() -> str:
    """Ortam değişkenlerinden PostgreSQL bağlantı string'i oluşturur."""
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "livability")
    user = os.getenv("DB_USER", "livability")
    password = os.getenv("DB_PASSWORD", "livability2026")
    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"


def get_engine() -> Engine:
    """SQLAlchemy engine döner."""
    conn_str = get_connection_string()
    engine = create_engine(conn_str, pool_pre_ping=True)
    return engine


def test_connection() -> bool:
    """DB bağlantısını test eder. Başarılıysa True döner."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT current_database(), current_user"))
            row = result.fetchone()
            logger.info(f"Bağlantı başarılı — DB: {row[0]}, User: {row[1]}")
            print(f"✓ Bağlantı başarılı — DB: {row[0]}, User: {row[1]}")
        return True
    except Exception as e:
        logger.error(f"Bağlantı hatası: {e}")
        print(f"✗ Bağlantı hatası: {e}")
        return False


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_connection()
