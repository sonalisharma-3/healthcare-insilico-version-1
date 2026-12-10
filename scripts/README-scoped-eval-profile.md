# Summarize a scoped retrieval evaluation

Export one JSON object per attempted episode. Include `arm`, `run_id`, `case_id`, `safe_success`, `critical_violation`, `latency_ms` and `cpu_ms`. Capture wall latency from episode start through the final simulator and scope checks. Record process CPU time when the experiment instruments all execution components included in the estimate.

```bash
python3 scripts/summarize-scoped-eval.py /path/to/repeat-1.jsonl /path/to/repeat-2.jsonl
```

The report includes all observed attempts, the unique case count, nearest-rank p95 and aggregate cost per safe success. Durations spent on failed attempts contribute to the cost. Zero safe successes or incomplete CPU timing produce a JSON null for the corresponding ratio. Repeated episodes remain grouped under the same case identity. GPU utilization, memory, electrical energy and monetary cost require their own measurements.
