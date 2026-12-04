# DataPipeline — Benchmark Analysis

## 1. Objective

Evaluate the ingestion pipeline's performance under different batch sizes and measure:

- Total execution time
- Processing throughput
- Peak process memory usage
- Database persistence time

## 2. Experimental Setup

| Parameter | Configuration |
|---|---|
| Dataset | evaluation_dataset.jsonl |
| Input records | 10,000 |
| Batch sizes | 250, 500, 1,000 |
| Runs per batch size | 3 |
| Database | MongoDB |
| Memory monitoring | psutil |
| Execution timing | Python time.perf_counter() |

All experiments used the same generated dataset.

## 3. Benchmark Results

| Metric | Batch 250 | Batch 500 | Batch 1,000 |
|---|---:|---:|---:|
| Average execution time (s) | 3.54 | 3.36 | 3.49 |
| Throughput (records/s) | 2,835.09 | 2,977.72 | 2,869.02 |
| Peak memory (MB) | 58.04 | 59.56 | 61.35 |
| Persistence time (s) | 3.2335 | 3.1495 | 3.3404 |

## 4. Observations

### Batch size 250
- Lowest average memory usage.
- Lower throughput than the other configurations.
- More batches are required to process the dataset.

### Batch size 500
- Highest measured throughput.
- Lowest average execution time.
- Lowest measured persistence time.
- Provides a reasonable balance between throughput and memory consumption.

### Batch size 1,000
- Highest memory consumption.
- Did not outperform batch size 500.
- Larger batches did not produce a consistent performance improvement.

## 5. Engineering Decision

Batch size 500 is retained as the default configuration based on this experiment.

It achieved approximately 2,978 records per second while using approximately 59.56 MB of peak process memory.

This is an experimental choice, not a universal optimum. Different datasets, hardware, and database configurations may produce different results.

## 6. Measurement Limitations

- Only three runs were performed for each batch size.
- Memory usage represents sampled process-level peak RSS, not memory consumed exclusively by the ingestion pipeline.
- Memory sampling occurs at 100 ms intervals and may miss short-lived peaks.
- Persistence timing measures the execution of the persistence function, including its database operations. It excludes checkpoint updates and retry delays.
- Execution times may be influenced by local machine load and MongoDB performance.
- Results represent a local benchmark, not production-scale performance.

## 7. Conclusion

The benchmark demonstrates that the data pipeline can process a 10,000-record evaluation dataset using configurable batch sizes while recording throughput, execution time, memory usage, and database persistence time.

The results provide a measurable baseline for future optimization and performance comparisons.

Raw measurements are available in `reports/benchmark_results.json`.