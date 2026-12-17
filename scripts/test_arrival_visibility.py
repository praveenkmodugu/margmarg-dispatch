import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"

def load_json(name):
    with open(DATA / name, encoding="utf-8") as file:
        return json.load(file)

waypoints = load_json("waypoints.json")
route = load_json("route.json")
forecasts = load_json("open_meteo_sample.json")

timezone = ZoneInfo("Asia/Kolkata")
departure = datetime(2026, 12, 23, 0, 0, tzinfo=timezone)
speed_kmh = 80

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

waypoint_lookup = {w["id"]: w for w in waypoints}
used_forecasts = set()

print("MARGMARG ARRIVAL-TIME VISIBILITY BRIEFING")
print("=" * 75)
print("Route:", route["route_name"])
print("Departure:", departure.strftime("%d %b %Y, %I:%M %p IST"))
print("Assumed average speed:", speed_kmh, "km/h")
print()

for route_point in route["waypoints"]:
    waypoint_id = route_point["id"]

    if waypoint_id not in waypoint_lookup:
        raise ValueError(f"Missing waypoint configuration: {waypoint_id}")

    waypoint = waypoint_lookup[waypoint_id]

    candidates = []

    for index, forecast in enumerate(forecasts):
        distance = distance_km(
            waypoint["latitude"],
            waypoint["longitude"],
            forecast["latitude"],
            forecast["longitude"],
        )
        candidates.append((distance, index, forecast))

    offset, index, forecast = min(
        candidates, key=lambda item: item[0]
    )

    if index in used_forecasts:
        raise ValueError("Duplicate forecast assigned to a waypoint")

    if offset > 10:
        raise ValueError(f"Forecast grid too far from {waypoint_id}")

    used_forecasts.add(index)

    km = route_point["km_from_start"]
    arrival = departure + timedelta(hours=km / speed_kmh)

    forecast_hour = arrival.replace(
        minute=0, second=0, microsecond=0, tzinfo=None
    )
    timestamp = forecast_hour.isoformat(timespec="minutes")

    hourly = forecast["hourly"]
    times = hourly["time"]
    values = hourly["visibility"]

    if timestamp not in times:
        raise ValueError(
            f"Forecast timestamp unavailable for {waypoint_id}: {timestamp}"
        )

    visibility = values[times.index(timestamp)]

    if visibility is None:
        reading = "Unavailable"
    else:
        reading = f"{visibility:.0f} m ({visibility / 1000:.2f} km)"

    print(waypoint["name"])
    print(f"  Distance: {km} km")
    print(f"  Estimated arrival: {arrival.strftime('%I:%M:%S %p IST')}")
    print(f"  Forecast hour used: {timestamp} IST")
    print(f"  Forecast visibility: {reading}")
    print(f"  Forecast grid offset: {offset:.2f} km")
    print()

print("=" * 75)
print("Arrival-time visibility lookup completed.")
print("NOTE: Uses hourly model forecasts and an assumed constant speed.")
print("These values are not live roadside visibility measurements.")
