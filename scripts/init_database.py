from sqlalchemy import inspect

from backend.app.db.base import Base
from backend.app.db.session import engine
from backend.app.models import entities


def main():
    Base.metadata.create_all(bind=engine)

    tables = inspect(engine).get_table_names()

    print("Database initialization successful")
    print("Available tables:")

    for table in sorted(tables):
        print(f"  - {table}")

    required = {
        "users",
        "model_versions",
        "url_checks",
        "domain_policies",
        "feedback_reports",
    }

    assert required.issubset(set(tables))

    print("All required tables verified")


if __name__ == "__main__":
    main()
