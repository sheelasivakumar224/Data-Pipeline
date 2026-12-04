
from pathlib import Path

from app.database.connection import (
    connect_to_database,
    close_database_connection,
)
from app.ingestion.orchestrator import run_ingestion_job


def main():
    dataset_path = Path("datasets/raw/evaluation_dataset.jsonl")

    connect_to_database()

    try:
        result = run_ingestion_job(
            file_path=dataset_path,
            batch_size=500,
        )

        print("\nINGESTION RESULT")
        print("================")
        for key, value in result.items():
            print(f"{key}: {value}")

    finally:
        close_database_connection()


if __name__ == "__main__":
    main()
