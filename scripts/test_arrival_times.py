import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parent.parent

with open(PROJECT / "data/route.json", encoding="utf-8") as file:
    route = json.load(file)

speed_kmh = 80
timezone = ZoneInfo("Asia/Kolkata")

departure = datetime(
    2026, 12, 23, 0, 0, tzinfo=timezone
)

waypoints = route["waypoints"]

print("MARGMARG ARRIVAL TIME CALCULATION")
print("=" * 55)
print("Route:", route["route_name"])
print("Assumed average speed:", speed_kmh, "km/h")
print("Departure:", departure.strftime("%d %b %Y, %I:%M %p IST"))
print()
print(f"{'Waypoint':<18} {'Distance':<12} {'Arrival time'}")
print("-" * 55)

for waypoint in waypoints:
    distance = waypoint["km_from_start"]
    travel_hours = distance / speed_kmh
    arrival = departure + timedelta(hours=travel_hours)

    print(
        f"{waypoint['id']:<18} "
        f"{distance:>5} km       "
        f"{arrival.strftime('%I:%M:%S %p')}"
    )

print()
print("Total estimated travel time:",
      str(timedelta(hours=route["route_distance_km"] / speed_kmh)))
print()
print("NOTE: Estimates exclude traffic, stops and delays.")
