import json
import math
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"

with open(DATA / "waypoints.json", encoding="utf-8") as file:
    waypoints = json.load(file)

with open(DATA / "open_meteo_sample.json", encoding="utf-8") as file:
    forecasts = json.load(file)

def distance_km(lat1, lon1, lat2, lon2):
    radius = 6371
    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))

if not isinstance(forecasts, list):
    forecasts = [forecasts]

if len(waypoints) != len(forecasts):
    raise ValueError("Waypoint count and forecast count do not match.")

used_forecasts = set()

print("MARGMARG FORECAST VALIDATION")
print("=" * 40)

for waypoint in sorted(waypoints, key=lambda item: item["sequence"]):
    candidates = []

    for index, forecast in enumerate(forecasts):
        distance = distance_km(
            waypoint["latitude"],
            waypoint["longitude"],
            forecast["latitude"],
            forecast["longitude"],
        )
        candidates.append((distance, index, forecast))

    distance, index, forecast = min(candidates, key=lambda item: item[0])

    if index in used_forecasts:
        raise ValueError(f"Duplicate forecast assigned to {waypoint['name']}")

    if distance > 10:
        raise ValueError(f"Forecast grid point too far from {waypoint['name']}")

    used_forecasts.add(index)

    hourly = forecast.get("hourly", {})
    times = hourly.get("time", [])
    visibility = hourly.get("visibility", [])

    if not times or len(times) != len(visibility):
        raise ValueError(f"Invalid hourly data for {waypoint['name']}")

    missing = sum(value is None for value in visibility)

    print(f"\n{waypoint['sequence']}. {waypoint['name']}")
    print(f"   Forecast grid: {forecast['latitude']}, {forecast['longitude']}")
    print(f"   Distance from waypoint: {distance:.2f} km")
    print(f"   Forecast hours: {len(times)}")
    print(f"   Missing visibility values: {missing}")

print("\n" + "=" * 40)
print("All waypoint-to-forecast matches validated.")
