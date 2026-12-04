from pymongo import UpdateOne

from app.database.connection import get_database

COMPARISON_FIELDS = (
    "prompt",
    "response",
    "reference",
    "evaluator_label",
    "model_name",
    "model_version",
)

def get_evaluation_record_collection():
    database =  get_database()
    collection = database["evaluation_records"]

    collection.create_index([("dataset_id", 1), ("sample_id", 1)], unique = True, name = "unique_dataset_sample")
    return collection

def save_evaluation_records(records):
    records = list(records)
    if not records:
        return {
            "inserted_count" : 0,
            "matched_count": 0,
        }
    collection  = get_evaluation_record_collection()

    existing_records = collection.find(
        {
            "$or": [
                {
                    "dataset_id": record.dataset_id,
                    "sample_id": record.sample_id,
                }
                for record in records
            ]
        }
    )

    existing_by_key = {
        (record["dataset_id"], record["sample_id"]): record
        for record in existing_records
    }

    for record in records:
        key = (record.dataset_id, record.sample_id)
        existing = existing_by_key.get(key)

        if existing is None:
            continue

        record_data = record.model_dump(mode="python")

        is_identical = all(
            existing.get(field) == record_data[field]
            for field in COMPARISON_FIELDS
        )
        if not is_identical:
            raise ValueError(
                f"Conflicting record detected: {record.sample_id}"
            )


    operations = []

    for record in records:
        record_data = record.model_dump(mode="python")

        operations.append(
            UpdateOne({
                "dataset_id": record.dataset_id,
                "sample_id":record.sample_id
            },{
                "$setOnInsert":record_data,
            },
            upsert = True
            )
        )

    if not operations:
        return {
            "inserted_count": 0,
            "matched_count": 0,
        }

    result = collection.bulk_write(
        operations, ordered=False
    )

    return {
        "inserted_count" : result.upserted_count,
        "matched_count": result.matched_count
    }