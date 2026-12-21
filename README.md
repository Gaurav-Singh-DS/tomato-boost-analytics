# Boost Intelligence

A reproducible analytics warehouse, causal rollout evaluation, incident drilldown, dashboards and read-only natural-language SQL analyst for the Tomato Ads challenge.

## Run locally

Python 3.10+ and SQLite (bundled with Python) are sufficient for the warehouse and reports. The analyst reads the semantic model with PyYAML.

```bash
python3 -m pip install -r requirements.txt
python3 build.py --source /path/to/extracted/dataset
python3 analyze.py
python3 bonus.py
python3 make_readout.py
python3 evaluate.py
python3 server.py
```

Open http://localhost:8000. The default source is the parent directory, matching the downloaded extract layout. Use `PORT` to choose another port. The warehouse is rebuilt from the public dataset and excluded from version control because of size. The PDF is served at `/executive.pdf`.

## Submission assets

- [Metric contract](models/metrics.yaml), [warehouse SQL](models/warehouse.sql), [integrity tests](models/tests.sql), [data dictionary](docs/data-dictionary.md)
- [15-question answer table](output/answer_table.csv), including executable SQLite queries
- [Causal evaluation and root cause](docs/methodology.md), [machine-readable results](output/analysis.json)
- [Two-page executive readout](output/executive-readout.pdf)
- [Forecast and anomaly alerts](output/bonus.json)
- [Analyst evaluation](output/evaluation.json)

## API contract

```bash
curl -X POST http://localhost:8000/api/ask -H 'Content-Type: application/json' -d '{"question":"What is the overall CTR of Boost?"}'
```

Returns exactly `answer`, `value`, and `sql`. The UI calls the companion chart endpoint with the same question. The analyst uses deterministic natural-language routing and SQL generation from the semantic YAML, with parameter dimensions restricted to known fields. SQLite opens read-only, authorizes SELECT/READ/functions only, and refuses data-change requests. It asks for clarification when the metric or scope is underspecified. Unseen paraphrases can still fail; this is a rule-based semantic planner and does not use a hosted LLM.

## Deploy

Build via Docker. The image downloads the public release asset at build time if the extracted CSVs are absent from the build context's `data/` directory, creates the warehouse and exposes the web server. The release URL has not been verified from this restricted network. Set PORT if required by the host.
