
from app.database.connection import (
    connect_to_database,
    close_database_connection,
    get_database,
)

JOB_ID = "dae5c12d-41d8-4b68-a869-66e0780c7791"
DATASET_ID = "8edbb9cf-8dc0-42ad-b8bf-9a594742b24f"


def main():
    connect_to_database()

    try:
        database = get_database()

        print("MONGODB VERIFICATION")
        print("====================")

        print(
            "Evaluation records:",
            database["evaluation_records"].count_documents(
                {"dataset_id": DATASET_ID}
            ),
        )

        print(
            "Rejected records:",
            database["rejected_records"].count_documents(
                {"job_id": JOB_ID}
            ),
        )

        print(
            "Checkpoints:",
            database["batch_checkpoints"].count_documents(
                {"job_id": JOB_ID}
            ),
        )

        print(
            "Completed checkpoints:",
            database["batch_checkpoints"].count_documents(
                {
                    "job_id": JOB_ID,
                    "status": "completed",
                }
            ),
        )

        print(
            "Stored job:",
            database["ingestion_jobs"].find_one(
                {"job_id": JOB_ID},
                {"_id": 0},
            ),
        )

    finally:
        close_database_connection()


if __name__ == "__main__":
    main()
