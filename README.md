# MargMarg Dispatch

**Winter Visibility Briefings for Indian Intercity Road Operators**

MargMarg Dispatch is a hackathon prototype that compares forecast visibility along a predefined highway journey for different departure times.

## The Problem

Winter fog can affect road visibility. Intercity operators with flexible schedules need a way to examine forecast conditions along their journey before planning a departure.

## What MargMarg Does

- Compares up to three departure times.
- Estimates vehicle arrival times at four highway waypoints.
- Retrieves hourly visibility forecasts from Open-Meteo.
- Matches waypoint arrival estimates with hourly forecast timestamps.
- Displays visibility comparisons in a web interface.
- Shows forecast sources and limitations.

## Demonstration Route

Greater Noida Zero Point to Agra Toll Plaza via Yamuna Expressway.

Approximately 150 km, using four predefined waypoints.

## Technology

- Python 3.12
- HTML, CSS and JavaScript
- Open-Meteo Forecast API
- AWS Lambda-compatible Python handler
- AWS SAM CLI
- Docker for local Lambda simulation

## Project Structure

- `backend/` — Python API and local server
- `data/` — Route, waypoint and sample forecast data
- `events/` — Lambda test events
- `frontend/` — Web application
- `scripts/` — Forecast and route calculation scripts
- `tests/` — Automated backend tests
- `template.yaml` — AWS SAM configuration

## Run Locally

Start the application:

```bash
python3 backend/local_server.py
```

Open http://127.0.0.1:8000

## Run Automated Tests

```bash
python3 -m unittest discover -s tests -v
```

## Run with AWS SAM Locally

Validate:

```bash
sam validate --lint --template-file template.yaml --region ap-south-1
```

Build:

```bash
sam build --template-file template.yaml
```

Start the local API:

```bash
sam local start-api --host 0.0.0.0 --port 3000
```

Available endpoints:

- `GET /health`
- `POST /briefing`

Example request:

```json
{
  "departure_date": "2026-12-23",
  "departure_times": ["00:00", "02:00", "04:00"],
  "average_speed_kmh": 80
}
```

## Weather Data Attribution

Weather forecast data provided by Open-Meteo.

Source data licensed under CC BY 4.0.

https://open-meteo.com/

## Limitations

- Forecasts are model estimates, not roadside measurements.
- Forecast grid points may differ from requested waypoint coordinates.
- Forecast values are hourly, not minute-by-minute.
- Travel times use an assumed constant average speed.
- Traffic, stops and unexpected delays are not included.
- This prototype does not provide navigation or road-safety recommendations.

## Project Status

Working local prototype with live forecast integration and AWS SAM local testing.

**This project has not been deployed to AWS cloud services.**
