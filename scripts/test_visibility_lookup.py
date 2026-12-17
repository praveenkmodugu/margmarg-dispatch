import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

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

now = datetime.now(ZoneInfo("Asia/Kolkata"))
target = (
    now.replace(minute=0, second=0, microsecond=0, tzinfo=None)
    + timedelta(hours=1)
)
target_time = target.isoformat(timespec="minutes")

print("MARGMARG VISIBILITY LOOKUP")
print("=" * 45)
print("Forecast timestamp:", target_time)

used_forecasts = set()

for waypoint in sorted(waypoints, key=lambda item: item["sequence"]):
    matches = []

    for index, forecast in enumerate(forecasts):
        distance = distance_km(
            waypoint["latitude"],
            waypoint["longitude"],
            forecast["latitude"],
            forecast["longitude"],
        )
        matches.append((distance, index, forecast))

    distance, index, forecast = min(matches, key=lambda item: item[0])

    if index in used_forecasts:
        raise ValueError("Two waypoints matched the same forecast.")

    used_forecasts.add(index)

    hourly = forecast["hourly"]
    times = hourly["time"]
    visibility = hourly["visibility"]

    if target_time not in times:
        raise ValueError(f"Timestamp not found: {target_time}")

    position = times.index(target_time)
    value = visibility[position]

    if value is None:
        reading = "Unavailable"
    else:
        reading = f"{value:.0f} metres ({value / 1000:.2f} km)"

    print(f"\n{waypoint['sequence']}. {waypoint['name']}")
    print(f"   Forecast visibility: {reading}")
    print(f"   Forecast grid offset: {distance:.2f} km")

print("\n" + "=" * 45)
print("Visibility lookup completed.")
