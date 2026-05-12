import sys
import logging
logging.basicConfig(level=logging.DEBUG)

print('1', flush=True)
try:
    from sqlalchemy import create_engine
    print('2', flush=True)
    import os
    from dotenv import load_dotenv
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    print(f'URL is set: {bool(url)}', flush=True)
    engine = create_engine(url, echo=True)
    print('3', flush=True)
    from src.database.models import Base
    print('4', flush=True)
    Base.metadata.create_all(bind=engine)
    print('5', flush=True)
except Exception as e:
    print(f"Error: {e}", flush=True)
