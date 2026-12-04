from pymongo import UpdateOne

from app.database.connection import get_database
from app.schemas.rejected_record import RejectedRecord


def get_rejected_record_collection():
    database = get_database()
    collection = database["rejected_records"]

    collection.create_index(
        [("job_id", 1), ("record_number", 1)],
        unique=True,
        name="unique_job_rejected_record",
    )

    return collection


def save_rejected_records(records):
    records = list(records)

    if not records:
        return {
            "inserted_count": 0,
            "matched_count": 0,
        }

    collection = get_rejected_record_collection()

    operations = []

    for record in records:
        record_data = record.model_dump(mode="python")

        operations.append(
            UpdateOne(
                {
                    "job_id": record.job_id,
                    "record_number": record.record_number,
                },
                {
                    "$setOnInsert": record_data,
                },
                upsert=True,
            )
        )

    result = collection.bulk_write(
        operations,
        ordered=False,
    )

    return {
        "inserted_count": result.upserted_count,
        "matched_count": result.matched_count,
    }


def get_rejected_records(job_id: str, skip: int = 0, limit: int = 100):
    collection = get_rejected_record_collection()

    query = {"job_id": job_id}

    total_records = collection.count_documents(query)

    records = list(
        collection.find(
            query,
            {
                "_id": 0,
                "record_number": 1,
                "raw_data": 1,
                "rejection_reasons": 1,
            },
        )
        .sort("record_number", 1)
        .skip(skip)
        .limit(limit)
    )

    return {
        "total": total_records,
        "records": records,
    }
