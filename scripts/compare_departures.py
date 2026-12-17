import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"

def load_json(filename):
    with open(DATA / filename, encoding="utf-8") as file:
        return json.load(file)

waypoints = load_json("waypoints.json")
route = load_json("route.json")
forecasts = load_json("open_meteo_sample.json")

if not isinstance(forecasts, list):
    forecasts = [forecasts]

timezone = ZoneInfo("Asia/Kolkata")
speed_kmh = 80

def distance_km(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat, dlon = lat2 - lat1, lon2 - lon1

    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 6371 * 2 * math.asin(math.sqrt(h))

waypoint_lookup = {w["id"]: w for w in waypoints}
forecast_lookup = {}
used = set()

# Match every route waypoint to its nearest unique forecast grid.
for point in route["waypoints"]:
    waypoint = waypoint_lookup[point["id"]]

    candidates = []
    for index, forecast in enumerate(forecasts):
        distance = distance_km(
            (waypoint["latitude"], waypoint["longitude"]),
            (forecast["latitude"], forecast["longitude"])
        )
        candidates.append((distance, index, forecast))

    offset, index, forecast = min(candidates, key=lambda x: x[0])

    if index in used or offset > 10:
        raise ValueError(f"Invalid forecast match: {point['id']}")

    used.add(index)

    hourly = forecast["hourly"]

    if len(hourly["time"]) != len(hourly["visibility"]):
        raise ValueError(f"Invalid hourly data: {point['id']}")

    forecast_lookup[point["id"]] = {
        "forecast": forecast,
        "offset": offset,
        "time_index": {
            timestamp: i
            for i, timestamp in enumerate(hourly["time"])
        }
    }

departures = [
    datetime(2026, 12, 23, hour, 0, tzinfo=timezone)
    for hour in (0, 2, 4)
]

print("MARGMARG DISPATCH - DEPARTURE COMPARISON")
print("=" * 85)
print("Route:", route["route_name"])
print("Assumed average speed:", speed_kmh, "km/h")
print("Forecast date: 23 December 2026")
print("Forecast rule: Latest hourly timestamp at or before arrival")
print()

for departure in departures:
    print("=" * 85)
    print("DEPARTURE:", departure.strftime("%I:%M %p IST"))
    print("-" * 85)

    readings = []

    for point in route["waypoints"]:
        waypoint = waypoint_lookup[point["id"]]
        km = point["km_from_start"]

        arrival = departure + timedelta(hours=km / speed_kmh)
        forecast_hour = arrival.replace(
            minute=0, second=0, microsecond=0, tzinfo=None
        )
        timestamp = forecast_hour.isoformat(timespec="minutes")

        match = forecast_lookup[point["id"]]
        forecast = match["forecast"]
        hourly = forecast["hourly"]

        position = match["time_index"].get(timestamp)

        if position is None:
            raise ValueError(
                f"Forecast missing for {point['id']} at {timestamp}"
            )

        visibility = hourly["visibility"][position]

        if visibility is None:
            display = "Unavailable"
        else:
            display = f"{visibility:.0f} m"
            readings.append((visibility, waypoint["name"]))

        age_minutes = int((arrival - forecast_hour.replace(
            tzinfo=timezone
        )).total_seconds() / 60)

        print(f"\n{waypoint['name']}")
        print(f"  Estimated arrival: {arrival.strftime('%I:%M:%S %p')}")
        print(f"  Forecast timestamp: {timestamp}")
        print(f"  Forecast visibility: {display}")
        print(f"  Forecast age at arrival: {age_minutes} minutes")

    if readings:
        lowest, location = min(readings)
        print("\nLowest sampled waypoint visibility:",
              f"{lowest:.0f} m at {location}")
    else:
        print("\nLowest sampled waypoint visibility: Unavailable")

print("\n" + "=" * 85)
print("COMPARISON COMPLETED")
print("These are forecast comparisons, not road-safety recommendations.")
print("Actual visibility, traffic and travel times may differ.")
