import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"

SPEED_KMH = 80
FORECAST_DATE = "2026-12-23"
DEPARTURE_HOURS = (0, 2, 4)
TIMEZONE = ZoneInfo("Asia/Kolkata")


def load_json(filename):
    with open(DATA / filename, encoding="utf-8") as file:
        return json.load(file)


def distance_km(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 6371 * 2 * math.asin(math.sqrt(h))


def match_forecasts(waypoints, forecasts):
    matches = {}
    used = set()

    for waypoint in waypoints:
        candidates = []

        for index, forecast in enumerate(forecasts):
            distance = distance_km(
                (waypoint["latitude"], waypoint["longitude"]),
                (forecast["latitude"], forecast["longitude"])
            )
            candidates.append((distance, index, forecast))

        offset, index, forecast = min(
            candidates, key=lambda item: item[0]
        )

        if offset > 10:
            raise ValueError(
                f"Forecast grid too far from {waypoint['name']}"
            )

        if index in used:
            raise ValueError(
                f"Duplicate forecast assigned to {waypoint['name']}"
            )

        hourly = forecast.get("hourly", {})

        if len(hourly.get("time", [])) != len(
            hourly.get("visibility", [])
        ):
            raise ValueError(
                f"Invalid hourly data for {waypoint['name']}"
            )

        used.add(index)
        matches[waypoint["id"]] = (forecast, offset)

    return matches


def get_visibility(forecast, arrival):
    hourly = forecast["hourly"]
    arrival_local = arrival.replace(tzinfo=None)

    available = []

    for timestamp, value in zip(
        hourly["time"], hourly["visibility"]
    ):
        if value is None:
            continue

        forecast_time = datetime.fromisoformat(timestamp)
        difference = abs(
            (arrival_local - forecast_time).total_seconds()
        )

        available.append((difference, forecast_time, value))

    if not available:
        raise ValueError("No usable visibility forecast values.")

    difference, forecast_time, visibility = min(
        available, key=lambda item: item[0]
    )

    offset_minutes = difference / 60

    if offset_minutes > 30:
        raise ValueError(
            "Nearest forecast timestamp is more than 30 minutes away."
        )

    signed_offset = (
        arrival_local - forecast_time
    ).total_seconds() / 60

    return visibility, forecast_time, signed_offset


def main():
    waypoints = load_json("waypoints.json")
    route = load_json("route.json")
    forecasts = load_json("open_meteo_sample.json")

    if not isinstance(forecasts, list):
        forecasts = [forecasts]

    waypoint_lookup = {w["id"]: w for w in waypoints}

    if len(waypoint_lookup) != len(waypoints):
        raise ValueError("Duplicate waypoint IDs found.")

    matches = match_forecasts(waypoints, forecasts)

    route_points = route["waypoints"]
    distances = [p["km_from_start"] for p in route_points]

    if distances != sorted(distances):
        raise ValueError("Route waypoints are not in journey order.")

    print("MARGMARG DISPATCH BRIEFING")
    print("=" * 75)
    print("Route:", route["route_name"])
    print("Distance:", route["route_distance_km"], "km")
    print("Assumed average speed:", SPEED_KMH, "km/h")
    print("Forecast date:", FORECAST_DATE)
    print("Matching method: Nearest hourly forecast timestamp")
    print()

    for hour in DEPARTURE_HOURS:
        departure = datetime.fromisoformat(
            f"{FORECAST_DATE}T{hour:02d}:00"
        ).replace(tzinfo=TIMEZONE)

        readings = []

        print("-" * 75)
        print("DEPARTURE:", departure.strftime("%I:%M %p IST"))

        for point in route_points:
            waypoint_id = point["id"]

            if waypoint_id not in waypoint_lookup:
                raise ValueError(
                    f"Waypoint configuration missing: {waypoint_id}"
                )

            waypoint = waypoint_lookup[waypoint_id]
            km = point["km_from_start"]

            if not 0 <= km <= route["route_distance_km"]:
                raise ValueError(
                    f"Invalid route distance for {waypoint_id}"
                )

            arrival = departure + timedelta(hours=km / SPEED_KMH)

            forecast, grid_offset = matches[waypoint_id]

            visibility, forecast_time, signed_offset = get_visibility(
                forecast, arrival
            )

            if signed_offset > 0:
                offset_description = (
                    f"{signed_offset:.0f} min before arrival"
                )
            elif signed_offset < 0:
                offset_description = (
                    f"{abs(signed_offset):.0f} min after arrival"
                )
            else:
                offset_description = "exact arrival hour"

            readings.append((visibility, waypoint["name"]))

            print(f"\n{waypoint['name']}")
            print(f"  Distance: {km} km")
            print("  Estimated arrival:",
                  arrival.strftime("%I:%M:%S %p IST"))
            print("  Forecast timestamp:",
                  forecast_time.isoformat(timespec="minutes"))
            print("  Timestamp offset:", offset_description)
            print(f"  Forecast visibility: {visibility:.0f} m")
            print(f"  Forecast grid offset: {grid_offset:.2f} km")

        lowest, location = min(readings)

        print(
            f"\nLowest sampled visibility: {lowest:.0f} m at {location}"
        )

    print("\n" + "=" * 75)
    print("BRIEFING GENERATION COMPLETED")
    print("Forecasts are model estimates, not roadside measurements.")
    print("Travel times use an assumed constant speed.")
    print("This briefing does not assess or certify road safety.")


if __name__ == "__main__":
    main()
