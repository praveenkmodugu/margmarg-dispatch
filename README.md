cd /workspaces/margmarg-dispatch

cat > README.md <<'EOF'
# MargMarg Dispatch

**Winter Visibility Briefings for Indian Intercity Road Operators**

MargMarg Dispatch is a hackathon prototype that compares forecast visibility along a predefined highway journey for different departure times.

## The Problem

Winter fog can affect road visibility. Intercity operators with flexible schedules need a way to examine forecast conditions along their journey before planning a departure.

## What MargMarg Does

- Compares up to three departure times.
- Estimates vehicle arrival times at four highway waypoints.
- Retrieves hourly visibility forecasts from Open-Meteo.
- Matches waypoint arrival estimates with the nearest hourly forecast.
- Displays visibility comparisons in a web interface.
- Shows forecast timestamps, sources and limitations.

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

```text
margmarg-dispatch/
├── backend/
│   ├── app.py
│   └── local_server.py
├── data/
│   ├── route.json
│   ├── waypoints.json
│   └── open_meteo_sample.json
├── events/
│   ├── health.json
│   └── briefing.json
├── frontend/
│   └── index.html
├── scripts/
├── tests/
├── template.yaml
└── README.md
