from pathlib import Path
import threading
import time
import psutil
from statistics import mean
import json

from app.database.connection import connect_to_database, close_database_connection

from app.ingestion.orchestrator import run_ingestion_job

DATASET_PATH = Path("datasets/raw/evaluation_dataset.jsonl")
REPORT_PATH = Path("reports/benchmark_results.json")
BENCHMARK_DATABASE = "data_pipeline_benchmark"
BATCH_SIZES = [250, 500, 1000]
RUNS_PER_BATCH_SIZE = 3

def monitor_peak_memory(process, stop_event, memory_stats):
    while not stop_event.is_set():
        current_memory = process.memory_info().rss
        memory_stats["peak_memory"] = max(memory_stats["peak_memory"], current_memory)
        stop_event.wait(0.1)

def benchmark_single_run(batch_size):
    process = psutil.Process()

    memory_stats = {
        "peak_memory": process.memory_info().rss
    }

    stop_event = threading.Event()

    memory_thread = threading.Thread(
        target=monitor_peak_memory,
        args=(process, stop_event, memory_stats),
    )

    memory_thread.start()

    start_time = time.perf_counter()

    try:
        result = run_ingestion_job(
            file_path=DATASET_PATH,
            batch_size=batch_size,
        )
    finally:
        elapsed_time = time.perf_counter() - start_time

        stop_event.set()
        memory_thread.join()

        # Capture memory once more after ingestion.
        memory_stats["peak_memory"] = max(
            memory_stats["peak_memory"],
            process.memory_info().rss,
        )

    total_records = result["total_records"]

    return {
        "batch_size": batch_size,
        "execution_time_seconds": round(elapsed_time, 2),
        "throughput_records_per_second": round(
            total_records / elapsed_time,
            2,
        ),
        "peak_memory_mb": round(
            memory_stats["peak_memory"] / (1024 * 1024),
            2,
        ),
        "persistence_time_seconds": result.get(
            "total_persistence_time_seconds", 0.0
        ),
        "total_records": total_records,
        "status": result["status"],
    }

def run_benchmarks():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Benchmark dataset not found: {DATASET_PATH}"
        )

    all_results = []
    summary_results = []

    connect_to_database(BENCHMARK_DATABASE)

    try:
        # Execute benchmark runs
        for batch_size in BATCH_SIZES:
            print(f"\nBenchmarking batch size: {batch_size}")

            for run_number in range(1, RUNS_PER_BATCH_SIZE + 1):
                print(f"Run {run_number}/{RUNS_PER_BATCH_SIZE}")

                result = benchmark_single_run(batch_size)

                if result["status"] != "completed":
                    raise RuntimeError(
                        f"Benchmark run failed: {result}"
                    )

                all_results.append(result)
                print(result)

        # Display raw measurements
        print("\nRAW BENCHMARK RESULTS")
        print("=====================")

        for result in all_results:
            print(result)

        # Calculate average metrics
        print("\nBENCHMARK SUMMARY")
        print("=================")

        for batch_size in BATCH_SIZES:
            batch_results = [
                result
                for result in all_results
                if result["batch_size"] == batch_size
            ]

            average_time = mean(
                result["execution_time_seconds"]
                for result in batch_results
            )

            average_throughput = mean(
                result["throughput_records_per_second"]
                for result in batch_results
            )

            average_memory = mean(
                result["peak_memory_mb"]
                for result in batch_results
            )

            average_persistence_time = mean(
                result["persistence_time_seconds"]
                for result in batch_results
            )

            print(f"\nBatch size: {batch_size}")
            print(f"Average execution time: {average_time:.2f} seconds")
            print(f"Average throughput: {average_throughput:.2f} records/sec")
            print(f"Average peak memory: {average_memory:.2f} MB")
            print(
            f"Average persistence time: "
            f"{average_persistence_time:.4f} seconds"
)

            summary_results.append({
                "batch_size": batch_size,
                "average_execution_time_seconds": round(
                    average_time, 2
                ),
                "average_throughput_records_per_second": round(
                    average_throughput, 2
                ),
                "average_peak_memory_mb": round(
                    average_memory, 2
                ),
                "average_persistence_time_seconds": round(
                    average_persistence_time, 4
                ),
            })

        # Prepare JSON report
        report = {
            "dataset": str(DATASET_PATH),
            "total_records_per_run": 10000,
            "runs_per_batch_size": RUNS_PER_BATCH_SIZE,
            "raw_results": all_results,
            "summary": summary_results,
        }

        # Save report
        REPORT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with REPORT_PATH.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=4)

        print(f"\nBenchmark report saved to: {REPORT_PATH}")

    finally:
        close_database_connection()

if __name__ == "__main__":
    run_benchmarks()