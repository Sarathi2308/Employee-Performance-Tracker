from app.database.main.mysql import get_engine
from app.models import Base


def main() -> None:
    Base.metadata.create_all(bind=get_engine())
    print("Database tables created.")


if __name__ == "__main__":
    main()
