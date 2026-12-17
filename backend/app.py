import base64
import json
import math
from datetime import datetime, date, time, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"

API_URL = "https" + "://" + "api.open-meteo.com/v1/forecast"
TIMEZONE_OFFSET = timezone(timedelta(hours=5, minutes=30))

ATTRIBUTION = (
    "Weather forecast data provided by Open-Meteo. "
    "Source data licensed under CC BY 4.0."
)


def load_json(filename):
    with open(DATA / filename, encoding="utf-8") as file:
        return json.load(file)


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        },
        "body": json.dumps(body, allow_nan=False),
    }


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


def parse_body(event):
    body = event.get("body")

    if not body:
        raise ValueError("A JSON request body is required.")

    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")

    if isinstance(body, str):
        body = json.loads(body)

    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object.")

    return body


def fetch_forecasts(waypoints):
    latitudes = ",".join(
        str(w["latitude"]) for w in waypoints
    )
    longitudes = ",".join(
        str(w["longitude"]) for w in waypoints
    )

    params = urlencode({
        "latitude": latitudes,
        "longitude": longitudes,
        "hourly": "visibility",
        "forecast_days": 7,
        "timezone": "Asia/Kolkata",
    })

    request = Request(
        API_URL + "?" + params,
        headers={"User-Agent": "MargMarg-Dispatch/0.1"},
    )

    with urlopen(request, timeout=25) as result:
        data = json.loads(result.read().decode("utf-8"))

    if isinstance(data, dict):
        data = [data]

    if not isinstance(data, list) or len(data) != len(waypoints):
        raise ValueError("Weather provider returned unexpected locations.")

    return data


def match_forecasts(waypoints, forecasts):
    matches = {}
    used = set()

    for waypoint in waypoints:
        candidates = []

        for index, forecast in enumerate(forecasts):
            distance = distance_km(
                (waypoint["latitude"], waypoint["longitude"]),
                (forecast["latitude"], forecast["longitude"]),
            )
            candidates.append((distance, index, forecast))

        offset, index, forecast = min(
            candidates, key=lambda item: item[0]
        )

        if offset > 10:
            raise ValueError(
                f"Forecast grid is too far from {waypoint['name']}."
            )

        if index in used:
            raise ValueError(
                f"Duplicate forecast assigned to {waypoint['name']}."
            )

        hourly = forecast.get("hourly", {})

        times = hourly.get("time", [])
        values = hourly.get("visibility", [])

        if not times or len(times) != len(values):
            raise ValueError(
                f"Invalid forecast data for {waypoint['name']}."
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

        difference = (
            arrival_local - forecast_time
        ).total_seconds()

        available.append((abs(difference), forecast_time, value))

    if not available:
        raise ValueError("No visibility readings available.")

    difference, forecast_time, visibility = min(
        available, key=lambda item: item[0]
    )

    if difference > 1800:
        raise ValueError(
            "Nearest forecast timestamp is more than 30 minutes away."
        )

    signed_minutes = (
        arrival_local - forecast_time
    ).total_seconds() / 60

    return visibility, forecast_time, signed_minutes


def build_briefing(body):
    route = load_json("route.json")
    waypoints = load_json("waypoints.json")

    if not isinstance(waypoints, list) or not waypoints:
        raise ValueError("Waypoint configuration is empty.")

    waypoint_lookup = {w["id"]: w for w in waypoints}

    if len(waypoint_lookup) != len(waypoints):
        raise ValueError("Duplicate waypoint IDs found.")

    departure_date = date.fromisoformat(
        body.get("departure_date", "")
    )

    departure_times = body.get(
        "departure_times", ["00:00", "02:00", "04:00"]
    )

    if (
        not isinstance(departure_times, list)
        or not 1 <= len(departure_times) <= 5
    ):
        raise ValueError("Provide between 1 and 5 departure times.")

    parsed_times = []

    for value in departure_times:
        if not isinstance(value, str):
            raise ValueError("Departure times must use HH:MM format.")

        parsed_times.append(
            datetime.strptime(value, "%H:%M").time()
        )

    speed = body.get("average_speed_kmh", 80)

    if (
        isinstance(speed, bool)
        or not isinstance(speed, (int, float))
        or not math.isfinite(speed)
        or not 20 <= speed <= 120
    ):
        raise ValueError("Average speed must be between 20 and 120 km/h.")

    route_points = route["waypoints"]

    distances = [
        point["km_from_start"] for point in route_points
    ]

    if distances != sorted(distances):
        raise ValueError("Route waypoints are not in journey order.")

    if (
        distances[0] != 0
        or distances[-1] != route["route_distance_km"]
    ):
        raise ValueError("Route start or endpoint distance is invalid.")

    for point in route_points:
        if point["id"] not in waypoint_lookup:
            raise ValueError("A route waypoint has no configuration.")

    forecasts = fetch_forecasts(waypoints)
    matches = match_forecasts(waypoints, forecasts)

    options = []

    for departure_time in parsed_times:
        departure = datetime.combine(
            departure_date,
            departure_time,
            tzinfo=TIMEZONE_OFFSET,
        )

        readings = []
        waypoint_results = []

        for point in route_points:
            waypoint = waypoint_lookup[point["id"]]
            km = point["km_from_start"]

            arrival = departure + timedelta(hours=km / speed)

            forecast, grid_offset = matches[point["id"]]

            visibility, forecast_time, signed_minutes = get_visibility(
                forecast, arrival
            )

            if signed_minutes > 0:
                relation = "before_arrival"
            elif signed_minutes < 0:
                relation = "after_arrival"
            else:
                relation = "exact_arrival_time"

            readings.append((visibility, waypoint["name"]))

            waypoint_results.append({
                "waypoint_id": waypoint["id"],
                "name": waypoint["name"],
                "distance_from_start_km": km,
                "arrival_time": arrival.isoformat(),
                "forecast_timestamp": forecast_time.isoformat(
                    timespec="minutes"
                ),
                "forecast_offset_minutes": round(signed_minutes, 1),
                "forecast_timestamp_relation": relation,
                "visibility_m": visibility,
                "visibility_km": round(visibility / 1000, 2),
                "forecast_grid_latitude": forecast["latitude"],
                "forecast_grid_longitude": forecast["longitude"],
                "forecast_grid_offset_km": round(grid_offset, 2),
            })

        lowest_visibility, lowest_location = min(
            readings, key=lambda item: item[0]
        )

        options.append({
            "departure_time": departure.strftime("%H:%M"),
            "departure_at": departure.isoformat(),
            "estimated_arrival_at_destination": (
                waypoint_results[-1]["arrival_time"]
            ),
            "lowest_sampled_visibility_m": lowest_visibility,
            "lowest_visibility_waypoint": lowest_location,
            "waypoints": waypoint_results,
        })

    return {
        "route": {
            "id": route["route_id"],
            "name": route["route_name"],
            "distance_km": route["route_distance_km"],
        },
        "inputs": {
            "departure_date": departure_date.isoformat(),
            "departure_times": [
                t.strftime("%H:%M") for t in parsed_times
            ],
            "assumed_average_speed_kmh": speed,
            "timezone": "Asia/Kolkata",
        },
        "forecast_metadata": {
            "provider": "Open-Meteo",
            "retrieved_at_utc": datetime.now(
                timezone.utc
            ).isoformat(timespec="seconds"),
            "attribution": ATTRIBUTION,
            "sampling_method": "Nearest hourly forecast timestamp",
            "limitations": [
                "Forecasts are model estimates, not roadside measurements.",
                "Travel times use a constant assumed average speed.",
                "Traffic, stops and unexpected delays are not included.",
                "This briefing does not assess or certify road safety.",
            ],
        },
        "departure_options": options,
    }


def lambda_handler(event, context):
    event = event or {}
    request_context = event.get("requestContext") or {}
    http_context = request_context.get("http") or {}

    method = (
        http_context.get("method")
        or event.get("httpMethod")
        or "GET"
    ).upper()

    path = event.get("rawPath") or event.get("path") or "/"

    if method == "OPTIONS":
        return response(204, {})

    if method == "GET" and path.rstrip("/") == "/health":
        return response(200, {
            "status": "ok",
            "service": "MargMarg Dispatch API",
            "version": "0.2.0",
        })

    if method == "POST" and path.rstrip("/") == "/briefing":
        try:
            body = parse_body(event)
            result = build_briefing(body)
            return response(200, result)

        except (ValueError, KeyError, TypeError) as error:
            return response(400, {"error": str(error)})

        except (HTTPError, URLError, TimeoutError) as error:
            return response(502, {
                "error": "Weather provider request failed.",
                "details": str(error),
            })

        except Exception:
            return response(500, {
                "error": "Unexpected server error."
            })

    return response(404, {"error": "Endpoint not found"})
