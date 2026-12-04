from app.repositories.checkpoint_repository import get_job_checkpoints

def calculate_job_progress(job_id: str):
    checkpoints = get_job_checkpoints(job_id)

    completed_checkpoints = [
        checkpoint
        for checkpoint in checkpoints
        if checkpoint["status"] == "completed"
    ]

    return {
        "total_records": sum(
            checkpoint["end_record"] - checkpoint["start_record"] + 1
            for checkpoint in checkpoints
        ),
        "processed_records": sum(
            checkpoint["processed_records"]
            for checkpoint in completed_checkpoints
        ),
        "valid_records": sum(
            checkpoint["valid_records"]
            for checkpoint in completed_checkpoints
        ),
        "rejected_records": sum(
            checkpoint["rejected_records"]
            for checkpoint in completed_checkpoints
        ),
        "duplicate_records": sum(
            checkpoint["duplicate_records"]
            for checkpoint in completed_checkpoints
        ),
        "completed_batches": len(completed_checkpoints),
    }
