
def test_upload_valid_jsonl_file(api_client, tmp_path):
    file_path = tmp_path / "valid_dataset.jsonl"

    file_path.write_text(
        '{"sample_id":"eval_001",'
        '"prompt":"What is Python?",'
        '"response":"Python is a programming language.",'
        '"reference":null,'
        '"evaluator_label":"good",'
        '"model_name":"model_a",'
        '"model_version":"v1"}\n',
        encoding="utf-8",
    )

    with file_path.open("rb") as file:
        response = api_client.post(
            "/api/v1/ingestions",
            files={
                "file": (
                    "valid_dataset.jsonl",
                    file,
                    "application/json",
                )
            },
        )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "completed"
    assert result["total_records"] == 1
    assert result["job_id"]
    assert result["dataset_id"]


def test_upload_rejects_unsupported_file_extension(api_client):
    response = api_client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "dataset.csv",
                b"sample_id,prompt,response",
                "text/csv",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only .jsonl files are accepted"

def test_upload_rejects_empty_file(api_client):
    response = api_client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "empty_dataset.jsonl",
                b"",
                "application/json",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty"

def test_get_ingestion_status(api_client, tmp_path):
    file_path = tmp_path / "status_dataset.jsonl"

    file_path.write_text(
        '{"sample_id":"eval_002",'
        '"prompt":"What is SQL?",'
        '"response":"SQL is used to query databases.",'
        '"reference":null,'
        '"evaluator_label":"good",'
        '"model_name":"model_a",'
        '"model_version":"v1"}\n',
        encoding="utf-8",
    )

    with file_path.open("rb") as file:
        upload_response = api_client.post(
            "/api/v1/ingestions",
            files={
                "file": (
                    "status_dataset.jsonl",
                    file,
                    "application/json",
                )
            },
        )

    job_id = upload_response.json()["job_id"]

    response = api_client.get(
        f"/api/v1/ingestions/{job_id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["job_id"] == job_id
    assert result["status"] == "completed"
    assert result["total_records"] == 1
    assert result["processed_records"] == 1
    assert result["valid_records"] == 1
    assert result["rejected_records"] == 0
    assert result["duplicate_records"] == 0
    assert result["completed_batches"] == 1

def test_get_unknown_ingestion_status_returns_404(api_client):
    response = api_client.get(
        "/api/v1/ingestions/unknown_job_123"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Ingestion job not found"

def test_get_ingestion_checkpoints(api_client, tmp_path):
    file_path = tmp_path / "checkpoint_dataset.jsonl"

    file_path.write_text(
        '{"sample_id":"eval_003",'
        '"prompt":"What is an API?",'
        '"response":"An API allows software systems to communicate.",'
        '"reference":null,'
        '"evaluator_label":"good",'
        '"model_name":"model_a",'
        '"model_version":"v1"}\n',
        encoding="utf-8",
    )

    with file_path.open("rb") as file:
        upload_response = api_client.post(
            "/api/v1/ingestions",
            files={
                "file": (
                    "checkpoint_dataset.jsonl",
                    file,
                    "application/json",
                )
            },
        )

    job_id = upload_response.json()["job_id"]

    response = api_client.get(
        f"/api/v1/ingestions/{job_id}/checkpoints"
    )

    assert response.status_code == 200

    checkpoints = response.json()

    assert len(checkpoints) == 1
    assert checkpoints[0]["batch_number"] == 1
    assert checkpoints[0]["status"] == "completed"
    assert checkpoints[0]["processed_records"] == 1
    assert checkpoints[0]["valid_records"] == 1
    assert checkpoints[0]["rejected_records"] == 0

def test_get_ingestion_rejections(api_client, tmp_path):
    file_path = tmp_path / "rejection_dataset.jsonl"

    file_path.write_text(
        '{"sample_id":"eval_004",'
        '"prompt":"",'
        '"response":"This response is valid.",'
        '"reference":null,'
        '"evaluator_label":"good",'
        '"model_name":"model_a",'
        '"model_version":"v1"}\n',
        encoding="utf-8",
    )

    with file_path.open("rb") as file:
        upload_response = api_client.post(
            "/api/v1/ingestions",
            files={
                "file": (
                    "rejection_dataset.jsonl",
                    file,
                    "application/json",
                )
            },
        )

    job_id = upload_response.json()["job_id"]

    response = api_client.get(
        f"/api/v1/ingestions/{job_id}/rejections",
        params={"offset": 0, "limit": 5},
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total"] == 1
    assert result["limit"] == 5
    assert result["offset"] == 0
    assert len(result["records"]) == 1
    assert result["records"][0]["record_number"] == 1
    assert result["records"][0]["raw_data"]["prompt"] == ""
    assert result["records"][0]["rejection_reasons"]

import pytest


@pytest.mark.parametrize(
    "params",
    [
        {"offset": -1, "limit": 5},
        {"offset": 0, "limit": 0},
        {"offset": 0, "limit": 501},
    ],
)
def test_rejections_reject_invalid_pagination(api_client, params):
    response = api_client.get(
        "/api/v1/ingestions/unknown_job_123/rejections",
        params=params,
    )

    assert response.status_code == 400

def test_upload_rejects_file_exceeding_size_limit(api_client, monkeypatch):
    from app.api.routes import ingestion

    monkeypatch.setattr(
        ingestion,
        "MAX_UPLOAD_SIZE",
        10,
    )

    response = api_client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "large_dataset.jsonl",
                b"x" * 11,
                "application/json",
            )
        },
    )

    assert response.status_code == 413
    assert response.json()["detail"] == (
        "Uploaded file exceeds the 0 MB limit"
    )

def test_health_check_returns_503_when_database_fails(
    api_client,
    monkeypatch,
):
    from app.api.routes import ingestion
    from app.api import main

    def raise_database_error():
        raise RuntimeError("Database unavailable")

    monkeypatch.setattr(
        main,
        "get_database",
        raise_database_error,
        raising=False,
    )

    response = api_client.get("/health")

    assert response.status_code == 503

    result = response.json()["detail"]

    assert result["status"] == "unhealthy"
    assert result["service"] == "EvalPipe API"
    assert result["database"] == "disconnected"