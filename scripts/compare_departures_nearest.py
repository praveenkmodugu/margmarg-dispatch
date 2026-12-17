import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"

def load(name):
    with open(DATA / name, encoding="utf-8") as file:
        return json.load(file)

waypoints = load("waypoints.json")
route = load("route.json")
forecasts = load("open_meteo_sample.json")

if not isinstance(forecasts, list):
    forecasts = [forecasts]

def distance_km(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    return 6371 * 2 * math.asin(math.sqrt(h))

waypoint_by_id = {w["id"]: w for w in waypoints}
forecast_by_id = {}
used = set()

for point in route["waypoints"]:
    wp = waypoint_by_id[point["id"]]

    candidates = [
        (distance_km(
            (wp["latitude"], wp["longitude"]),
            (f["latitude"], f["longitude"])
        ), i, f)
        for i, f in enumerate(forecasts)
    ]

    offset, index, forecast = min(candidates, key=lambda x: x[0])

    if index in used or offset > 10:
        raise ValueError(f"Invalid forecast match: {point['id']}")

    hourly = forecast["hourly"]
    if len(hourly["time"]) != len(hourly["visibility"]):
        raise ValueError(f"Invalid hourly data: {point['id']}")

    used.add(index)
    forecast_by_id[point["id"]] = forecast

timezone = ZoneInfo("Asia/Kolkata")
speed_kmh = 80
departures = [
    datetime(2026, 12, 23, hour, 0, tzinfo=timezone)
    for hour in (0, 2, 4)
]

print("MARGMARG - NEAREST-HOUR DEPARTURE COMPARISON")
print("=" * 75)
print("Assumed average speed:", speed_kmh, "km/h")
print("Forecast date: 23 December 2026")

for departure in departures:
    print("\n" + "=" * 75)
    print("DEPARTURE:", departure.strftime("%I:%M %p IST"))

    readings = []

    for point in route["waypoints"]:
        wp = waypoint_by_id[point["id"]]
        arrival = departure + timedelta(
            hours=point["km_from_start"] / speed_kmh
        )

        hourly = forecast_by_id[point["id"]]["hourly"]
        times = hourly["time"]
        values = hourly["visibility"]

        arrival_naive = arrival.replace(tzinfo=None)

        valid_indices = [
            i for i, value in enumerate(values) if value is not None
        ]

        if not valid_indices:
            raise ValueError(f"No visibility data for {point['id']}")

        index = min(
            valid_indices,
            key=lambda i: abs(
                datetime.fromisoformat(times[i]) - arrival_naive
            )
        )

        forecast_time = datetime.fromisoformat(times[index])
        offset_minutes = abs(
            (arrival_naive - forecast_time).total_seconds()
        ) / 60

        visibility = values[index]
        readings.append((visibility, wp["name"]))

        print(f"\n{wp['name']}")
        print("  Estimated arrival:", arrival.strftime("%I:%M:%S %p IST"))
        print("  Selected forecast timestamp:", times[index])
        print(f"  Time offset from forecast hour: {offset_minutes:.0f} minutes")
        print(f"  Forecast visibility: {visibility:.0f} m")

    lowest, location = min(readings)
    print(f"\nLowest sampled visibility: {lowest:.0f} m at {location}")

print("\n" + "=" * 75)
print("Nearest-hour comparison completed.")
print("Forecasts are model estimates, not roadside measurements.")
print("Departure comparisons are not road-safety recommendations.")
