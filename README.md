# Tomato Boost Analytics

Tomato Boost Analytics is a dashboard and read-only SQL analyst for Tomato’s pay-per-click restaurant ads. It uses six months of data from nine cities to track ad performance, estimate how many orders Boost generated through its staggered rollout, and investigate Kolkata’s week-21 GMV decline.

The app includes an ads-team dashboard, a restaurant performance view, an incrementality analysis with confidence intervals, payment anomaly alerts, and a GMV forecast. The analyst generates SQLite queries using a YAML metric layer and displays the result, chart, and SQL. It runs locally without an API key.

## Run locally

Use Python 3.12. SQLite is included with Python.

```bash
git clone https://github.com/Gaurav-Singh-DS/tomato-boost-analytics.git
cd tomato-boost-analytics
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Download and extract the [organizer dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip). Pass the directory that directly contains the CSV files to the build command.

```bash
python build.py --source /path/to/extracted/dataset
python server.py
```

If you’re running from the original `tomato_ads_v1/boost-analytics` folder with the CSVs in the parent directory, use `python build.py --source ..`. The build creates `output/boost.sqlite`. For subsequent starts, activate the environment and run `python server.py`.

- [Dashboards, answer table, and analyst](http://localhost:8000/)
- [Two-page executive readout](http://localhost:8000/executive.pdf)

The repo includes the generated reports. To regenerate them and run the local 20-question analyst benchmark after building the warehouse, run:

```bash
python analyze.py
python bonus.py
python make_readout.py
python evaluate.py
```

## Deploy to the cloud

Use a Docker-capable host. Connect the GitHub repository, select the `main` branch, and set the build context to the repository root, where the `Dockerfile` lives. The image builds the SQLite warehouse and reports and starts the application with `python server.py`. The server listens on `0.0.0.0:8000` by default and reads `PORT` when the host supplies one.

On a clean GitHub checkout, the build downloads the dataset from the release mirror configured in `fetch_data.py`. The build environment needs outbound access to that mirror. If it is unavailable, extract the organizer CSVs into `data/` at the repository root and build from a Docker context that includes that directory. Use the resulting image on your host. The CSVs and generated SQLite database are Git-ignored.

To build and test the image locally, run these commands from the repository root:

```bash
docker build -t tomato-boost-analytics .
docker run --rm -p 8000:8000 tomato-boost-analytics
```

After deployment, use the host’s public base URL for the dashboards and analyst. The PDF is served at `/executive.pdf`. Verify both pages and send a test request to `/api/ask` on the deployed host.

## API contract

```bash
curl -X POST http://localhost:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the overall CTR of Boost?"}'
```

The endpoint returns exactly `answer`, `value`, and `sql`. The UI uses `/api/chart` for chart data. The analyst routes questions using rules, runs read-only SQL, refuses requests to change data, and asks for clarification on recognized ambiguities. The reported accuracy is from the local benchmark. Unfamiliar phrasing and some scope combinations can produce incorrect answers.

## Project artifacts

- [15-question answer table with SQL](output/answer_table.csv)
- [Metric definitions](models/metrics.yaml), [warehouse models](models/warehouse.sql), [data integrity checks](models/tests.sql), and [data dictionary](docs/data-dictionary.md)
- [Rollout and week-21 investigation methodology](docs/methodology.md) and [analysis results](output/analysis.json)
- [Analyst benchmark results](output/evaluation.json)
- [Forecast and anomaly alerts](output/bonus.json)
- [Two-page executive readout](output/executive-readout.pdf)
