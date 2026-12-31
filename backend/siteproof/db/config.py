import os

DEFAULT_DATABASE_URL = "postgresql+psycopg://siteproof:siteproof@127.0.0.1:5432/siteproof"


def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
