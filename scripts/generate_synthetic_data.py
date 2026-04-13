from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path


TRANSPORT_MODES = ("electric_bus", "tram")
DEPOTS = ("DEPOT_NORTH", "DEPOT_SOUTH")
WEATHER_CODES = ("clear", "rain", "snow", "wind")
MAINTENANCE_TYPES = ("planned_service", "battery_issue", "door_fault", "brake_check")
SEVERITY_LEVELS = ("low", "medium", "high")


@dataclass(frozen=True)
class Vehicle:
    vehicle_id: str
    transport_mode: str
    depot_id: str
    commissioned_at: date
    capacity: int
    energy_type: str


@dataclass(frozen=True)
class Route:
    route_id: str
    transport_mode: str
    depot_id: str
    route_name: str
    line_length_km: float
    planned_runtime_min: int


def dt_to_text(value: datetime | date) -> str:
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    return value.isoformat()


def make_datetime(service_date: date, hour: int, minute: int) -> datetime:
    return datetime.combine(service_date, time(hour=hour, minute=minute))


def intervals_overlap(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
    return start_a < end_b and start_b < end_a


def build_vehicles() -> list[Vehicle]:
    vehicles: list[Vehicle] = []
    for index in range(1, 9):
        depot = DEPOTS[0] if index <= 4 else DEPOTS[1]
        vehicles.append(
            Vehicle(
                vehicle_id=f"EBUS_{index:03d}",
                transport_mode="electric_bus",
                depot_id=depot,
                commissioned_at=date(2021, 1, min(index, 28)),
                capacity=85,
                energy_type="battery",
            )
        )
    for index in range(1, 5):
        depot = DEPOTS[0] if index <= 2 else DEPOTS[1]
        vehicles.append(
            Vehicle(
                vehicle_id=f"TRAM_{index:03d}",
                transport_mode="tram",
                depot_id=depot,
                commissioned_at=date(2019, 6, min(index * 3, 28)),
                capacity=180,
                energy_type="catenary",
            )
        )
    return vehicles


def build_routes() -> list[Route]:
    return [
        Route("R001", "electric_bus", "DEPOT_NORTH", "North Circular", 18.4, 62),
        Route("R002", "electric_bus", "DEPOT_NORTH", "University Connector", 12.7, 48),
        Route("R003", "electric_bus", "DEPOT_SOUTH", "Riverside Express", 21.1, 70),
        Route("R004", "electric_bus", "DEPOT_SOUTH", "Airport Feeder", 16.9, 58),
        Route("R101", "tram", "DEPOT_NORTH", "Central Tram Loop", 14.2, 52),
        Route("R102", "tram", "DEPOT_SOUTH", "Industrial Line", 19.3, 66),
    ]


def build_weather(service_dates: list[date], rng: random.Random) -> list[dict]:
    rows: list[dict] = []
    for service_date in service_dates:
        code = rng.choices(WEATHER_CODES, weights=(0.45, 0.25, 0.15, 0.15), k=1)[0]
        severe = code in {"snow", "wind"} and rng.random() < 0.55
        precipitation = round(rng.uniform(0, 8), 1) if code in {"rain", "snow"} else 0.0
        avg_temp = round(rng.uniform(-9, 4), 1) if code == "snow" else round(rng.uniform(2, 27), 1)
        wind = round(rng.uniform(2, 18 if severe else 10), 1)
        rows.append(
            {
                "service_date": dt_to_text(service_date),
                "avg_temp_c": avg_temp,
                "precipitation_mm": precipitation,
                "wind_mps": wind,
                "severe_weather_flag": int(severe),
                "condition_code": code,
            }
        )
    return rows


def build_maintenance_events(vehicles: list[Vehicle], service_dates: list[date], rng: random.Random) -> list[dict]:
    rows: list[dict] = []
    event_id = 1
    scheduled_vehicle_days: set[tuple[date, str]] = set()

    def add_event(
        vehicle: Vehicle,
        service_date: date,
        start_ts: datetime,
        duration_hours: int,
        maintenance_type: str,
        severity: str,
    ) -> None:
        nonlocal event_id

        scheduled_vehicle_days.add((service_date, vehicle.vehicle_id))
        rows.append(
            {
                "maintenance_event_id": f"ME_{event_id:05d}",
                "vehicle_id": vehicle.vehicle_id,
                "event_start_ts": dt_to_text(start_ts),
                "event_end_ts": dt_to_text(start_ts + timedelta(hours=duration_hours)),
                "maintenance_type": maintenance_type,
                "severity": severity,
                "source_system": "maintenance_journal",
            }
        )
        event_id += 1

    for service_date in service_dates:
        for depot in DEPOTS:
            depot_ebuses = [
                vehicle
                for vehicle in vehicles
                if vehicle.depot_id == depot and vehicle.transport_mode == "electric_bus"
            ]
            if rng.random() < 0.22:
                affected_count = rng.choice((2, 3))
                for vehicle in rng.sample(depot_ebuses, k=affected_count):
                    if (service_date, vehicle.vehicle_id) in scheduled_vehicle_days:
                        continue
                    add_event(
                        vehicle=vehicle,
                        service_date=service_date,
                        start_ts=make_datetime(service_date, rng.choice((5, 6, 14, 15)), rng.choice((0, 10, 20, 30, 40, 50))),
                        duration_hours=rng.choice((3, 4, 5)),
                        maintenance_type=rng.choice(("planned_service", "battery_issue", "door_fault")),
                        severity=rng.choices(SEVERITY_LEVELS, weights=(0.2, 0.45, 0.35), k=1)[0],
                    )

            depot_trams = [
                vehicle
                for vehicle in vehicles
                if vehicle.depot_id == depot and vehicle.transport_mode == "tram"
            ]
            if rng.random() < 0.1:
                for vehicle in depot_trams:
                    if (service_date, vehicle.vehicle_id) in scheduled_vehicle_days:
                        continue
                    add_event(
                        vehicle=vehicle,
                        service_date=service_date,
                        start_ts=make_datetime(service_date, rng.choice((6, 7, 15)), rng.choice((0, 10, 20, 30, 40, 50))),
                        duration_hours=rng.choice((2, 3, 4)),
                        maintenance_type=rng.choice(("planned_service", "brake_check")),
                        severity=rng.choices(SEVERITY_LEVELS, weights=(0.35, 0.45, 0.2), k=1)[0],
                    )

        for vehicle in vehicles:
            if (service_date, vehicle.vehicle_id) in scheduled_vehicle_days:
                continue
            if rng.random() < 0.08:
                add_event(
                    vehicle=vehicle,
                    service_date=service_date,
                    start_ts=make_datetime(service_date, rng.choice((5, 6, 7, 14, 15, 16)), rng.choice((0, 10, 20, 30, 40, 50))),
                    duration_hours=rng.choice((2, 3, 4, 6)),
                    maintenance_type=rng.choice(MAINTENANCE_TYPES),
                    severity=rng.choices(SEVERITY_LEVELS, weights=(0.5, 0.35, 0.15), k=1)[0],
                )
    return rows


def build_planned_trips(routes: list[Route], service_dates: list[date]) -> list[dict]:
    rows: list[dict] = []
    trip_id = 1
    for service_date in service_dates:
        for route in routes:
            start_hour = 5 if route.transport_mode == "electric_bus" else 5
            end_hour = 22 if route.transport_mode == "electric_bus" else 23
            headway = 90 if route.transport_mode == "electric_bus" else 75
            current_start = make_datetime(service_date, start_hour, 30 if route.transport_mode == "electric_bus" else 0)
            while current_start.hour < end_hour:
                planned_end = current_start + timedelta(minutes=route.planned_runtime_min)
                rows.append(
                    {
                        "planned_trip_id": f"PT_{trip_id:06d}",
                        "service_date": dt_to_text(service_date),
                        "route_id": route.route_id,
                        "transport_mode": route.transport_mode,
                        "depot_id": route.depot_id,
                        "planned_start_ts": dt_to_text(current_start),
                        "planned_end_ts": dt_to_text(planned_end),
                        "planned_runtime_min": route.planned_runtime_min,
                        "planned_distance_km": route.line_length_km,
                    }
                )
                current_start += timedelta(minutes=headway)
                trip_id += 1
    return rows


def choose_vehicle(
    route: Route,
    vehicles: list[Vehicle],
    maintenance_by_vehicle: dict[str, list[tuple[datetime, datetime]]],
    occupied_by_vehicle: dict[str, list[tuple[datetime, datetime]]],
    planned_start: datetime,
    planned_end: datetime,
) -> tuple[str | None, str | None]:
    candidates = [vehicle for vehicle in vehicles if vehicle.transport_mode == route.transport_mode and vehicle.depot_id == route.depot_id]
    candidates.sort(key=lambda vehicle: (len(occupied_by_vehicle.get(vehicle.vehicle_id, [])), vehicle.vehicle_id))
    for vehicle in candidates:
        blocked_by_maintenance = False
        for event_start, event_end in maintenance_by_vehicle.get(vehicle.vehicle_id, []):
            if event_start <= planned_start < event_end:
                blocked_by_maintenance = True
                break
        if blocked_by_maintenance:
            continue

        blocked_by_trip_assignment = any(
            intervals_overlap(planned_start, planned_end, busy_start, busy_end)
            for busy_start, busy_end in occupied_by_vehicle.get(vehicle.vehicle_id, [])
        )
        if not blocked_by_trip_assignment:
            return vehicle.vehicle_id, None
    return None, "no_available_vehicle"


def find_upcoming_maintenance_overlap(
    vehicle_id: str,
    maintenance_by_vehicle: dict[str, list[tuple[datetime, datetime]]],
    trip_start: datetime,
    trip_end: datetime,
) -> tuple[datetime, datetime] | None:
    overlapping_events = [
        (event_start, event_end)
        for event_start, event_end in maintenance_by_vehicle.get(vehicle_id, [])
        if trip_start < event_start < trip_end and intervals_overlap(trip_start, trip_end, event_start, event_end)
    ]
    if not overlapping_events:
        return None
    return min(overlapping_events, key=lambda event: event[0])


def build_trip_events(
    planned_trips: list[dict],
    vehicles: list[Vehicle],
    routes: dict[str, Route],
    weather_rows: list[dict],
    maintenance_rows: list[dict],
    rng: random.Random,
) -> list[dict]:
    maintenance_by_vehicle: dict[str, list[tuple[datetime, datetime]]] = {}
    for row in maintenance_rows:
        maintenance_by_vehicle.setdefault(row["vehicle_id"], []).append(
            (
                datetime.fromisoformat(row["event_start_ts"]),
                datetime.fromisoformat(row["event_end_ts"]),
            )
        )

    weather_by_date = {row["service_date"]: row for row in weather_rows}
    occupied_by_vehicle: dict[str, list[tuple[datetime, datetime]]] = {}
    rows: list[dict] = []
    event_id = 1
    sorted_trips = sorted(planned_trips, key=lambda trip: datetime.fromisoformat(trip["planned_start_ts"]))
    for trip in sorted_trips:
        route = routes[trip["route_id"]]
        planned_start = datetime.fromisoformat(trip["planned_start_ts"])
        planned_end = datetime.fromisoformat(trip["planned_end_ts"])
        vehicle_id, assignment_issue = choose_vehicle(
            route,
            vehicles,
            maintenance_by_vehicle,
            occupied_by_vehicle,
            planned_start,
            planned_end,
        )

        weather = weather_by_date[trip["service_date"]]
        severe_weather = bool(weather["severe_weather_flag"])

        if assignment_issue:
            rows.append(
                {
                    "event_id": f"TE_{event_id:07d}",
                    "planned_trip_id": trip["planned_trip_id"],
                    "event_type": "trip_cancelled",
                    "event_ts": dt_to_text(planned_start - timedelta(minutes=12)),
                    "vehicle_id": "",
                    "route_id": trip["route_id"],
                    "service_date": trip["service_date"],
                    "delay_min": "",
                    "reason_code": assignment_issue,
                }
            )
            event_id += 1
            continue

        if severe_weather and rng.random() < 0.18:
            rows.append(
                {
                    "event_id": f"TE_{event_id:07d}",
                    "planned_trip_id": trip["planned_trip_id"],
                    "event_type": "trip_cancelled",
                    "event_ts": dt_to_text(planned_start - timedelta(minutes=8)),
                    "vehicle_id": vehicle_id,
                    "route_id": trip["route_id"],
                    "service_date": trip["service_date"],
                    "delay_min": "",
                    "reason_code": "severe_weather",
                }
            )
            event_id += 1
            continue

        dispatch_delay = rng.randint(0, 6)
        if severe_weather:
            dispatch_delay += rng.randint(4, 12)
        arrival_delay = dispatch_delay + rng.randint(0, 7)
        if rng.random() < 0.08:
            arrival_delay += rng.randint(10, 18)

        actual_dispatch_ts = planned_start + timedelta(minutes=max(dispatch_delay - 2, 0))
        actual_start_ts = planned_start + timedelta(minutes=dispatch_delay)
        actual_end_ts = planned_end + timedelta(minutes=arrival_delay)
        maintenance_overlap = find_upcoming_maintenance_overlap(vehicle_id, maintenance_by_vehicle, actual_start_ts, actual_end_ts)

        if maintenance_overlap and rng.random() < 0.7:
            overlap_start, _ = maintenance_overlap
            events = [
                ("vehicle_dispatched", actual_dispatch_ts, dispatch_delay, ""),
                ("trip_started", actual_start_ts, dispatch_delay, "maintenance_overlap"),
            ]
            occupied_by_vehicle.setdefault(vehicle_id, []).append((planned_start, overlap_start))
            for event_type, event_ts, delay_min, reason_code in events:
                rows.append(
                    {
                        "event_id": f"TE_{event_id:07d}",
                        "planned_trip_id": trip["planned_trip_id"],
                        "event_type": event_type,
                        "event_ts": dt_to_text(event_ts),
                        "vehicle_id": vehicle_id,
                        "route_id": trip["route_id"],
                        "service_date": trip["service_date"],
                        "delay_min": delay_min,
                        "reason_code": reason_code,
                    }
                )
                event_id += 1
            continue

        if rng.random() < 0.018:
            occupied_by_vehicle.setdefault(vehicle_id, []).append((planned_start, planned_start + timedelta(minutes=20)))
            rows.append(
                {
                    "event_id": f"TE_{event_id:07d}",
                    "planned_trip_id": trip["planned_trip_id"],
                    "event_type": "vehicle_dispatched",
                    "event_ts": dt_to_text(actual_dispatch_ts),
                    "vehicle_id": vehicle_id,
                    "route_id": trip["route_id"],
                    "service_date": trip["service_date"],
                    "delay_min": dispatch_delay,
                    "reason_code": "pretrip_fault",
                }
            )
            event_id += 1
            continue

        if rng.random() < 0.028:
            interruption_ts = min(actual_start_ts + timedelta(minutes=rng.randint(12, 28)), actual_end_ts)
            occupied_by_vehicle.setdefault(vehicle_id, []).append((planned_start, interruption_ts))
            events = [
                ("vehicle_dispatched", actual_dispatch_ts, dispatch_delay, ""),
                ("trip_started", actual_start_ts, dispatch_delay, "technical_fault"),
            ]
            for event_type, event_ts, delay_min, reason_code in events:
                rows.append(
                    {
                        "event_id": f"TE_{event_id:07d}",
                        "planned_trip_id": trip["planned_trip_id"],
                        "event_type": event_type,
                        "event_ts": dt_to_text(event_ts),
                        "vehicle_id": vehicle_id,
                        "route_id": trip["route_id"],
                        "service_date": trip["service_date"],
                        "delay_min": delay_min,
                        "reason_code": reason_code,
                    }
                )
                event_id += 1
            continue

        occupied_by_vehicle.setdefault(vehicle_id, []).append((planned_start, actual_end_ts))
        events = [
            ("vehicle_dispatched", actual_dispatch_ts, dispatch_delay, ""),
            ("trip_started", actual_start_ts, dispatch_delay, ""),
            ("trip_completed", actual_end_ts, arrival_delay, ""),
        ]

        for event_type, event_ts, delay_min, reason_code in events:
            rows.append(
                {
                    "event_id": f"TE_{event_id:07d}",
                    "planned_trip_id": trip["planned_trip_id"],
                    "event_type": event_type,
                    "event_ts": dt_to_text(event_ts),
                    "vehicle_id": vehicle_id,
                    "route_id": trip["route_id"],
                    "service_date": trip["service_date"],
                    "delay_min": delay_min,
                    "reason_code": reason_code,
                }
            )
            event_id += 1
    return rows


def build_telemetry_daily(
    vehicles: list[Vehicle],
    service_dates: list[date],
    trip_events: list[dict],
    route_map: dict[str, Route],
    rng: random.Random,
) -> list[dict]:
    completed_trip_metrics: dict[tuple[str, str], dict[str, float]] = {}
    trip_event_groups: dict[str, list[dict]] = {}
    for row in trip_events:
        trip_event_groups.setdefault(row["planned_trip_id"], []).append(row)

    for trip_id, events in trip_event_groups.items():
        completed = next((event for event in events if event["event_type"] == "trip_completed"), None)
        started = next((event for event in events if event["event_type"] == "trip_started"), None)
        if not completed or not started:
            continue
        vehicle_id = completed["vehicle_id"]
        service_date = completed["service_date"]
        route = route_map[completed["route_id"]]
        key = (vehicle_id, service_date)
        aggregate = completed_trip_metrics.setdefault(
            key,
            {"mileage_km": 0.0, "runtime_min": 0.0, "trip_count": 0.0},
        )
        aggregate["mileage_km"] += route.line_length_km
        aggregate["runtime_min"] += route.planned_runtime_min + float(completed["delay_min"])
        aggregate["trip_count"] += 1

    rows: list[dict] = []
    for service_date in service_dates:
        for vehicle in vehicles:
            aggregate = completed_trip_metrics.get((vehicle.vehicle_id, dt_to_text(service_date)), None)
            mileage = round((aggregate["mileage_km"] if aggregate else 0.0) + rng.uniform(0.0, 2.5), 1)
            runtime = int((aggregate["runtime_min"] if aggregate else 0.0) + rng.randint(0, 25))
            idle = rng.randint(10, 90) if runtime > 0 else rng.randint(0, 20)
            energy_multiplier = 1.4 if vehicle.transport_mode == "electric_bus" else 2.3
            rows.append(
                {
                    "vehicle_id": vehicle.vehicle_id,
                    "service_date": dt_to_text(service_date),
                    "mileage_km": mileage,
                    "energy_kwh": round(mileage * energy_multiplier, 1),
                    "runtime_min": runtime,
                    "idle_min": idle,
                    "charging_sessions_count": rng.randint(1, 3) if vehicle.transport_mode == "electric_bus" and runtime > 0 else 0,
                }
            )
    return rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, mode="w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def generate_dataset(output_dir: Path, start_date: date, days: int, seed: int = 42) -> dict[str, int]:
    rng = random.Random(seed)
    service_dates = [start_date + timedelta(days=offset) for offset in range(days)]

    vehicles = build_vehicles()
    routes = build_routes()
    route_map = {route.route_id: route for route in routes}

    weather_rows = build_weather(service_dates, rng)
    maintenance_rows = build_maintenance_events(vehicles, service_dates, rng)
    planned_trip_rows = build_planned_trips(routes, service_dates)
    trip_event_rows = build_trip_events(planned_trip_rows, vehicles, route_map, weather_rows, maintenance_rows, rng)
    telemetry_rows = build_telemetry_daily(vehicles, service_dates, trip_event_rows, route_map, rng)

    write_csv(
        output_dir / "vehicles.csv",
        ["vehicle_id", "transport_mode", "depot_id", "commissioned_at", "capacity", "energy_type"],
        [
            {
                "vehicle_id": vehicle.vehicle_id,
                "transport_mode": vehicle.transport_mode,
                "depot_id": vehicle.depot_id,
                "commissioned_at": dt_to_text(vehicle.commissioned_at),
                "capacity": vehicle.capacity,
                "energy_type": vehicle.energy_type,
            }
            for vehicle in vehicles
        ],
    )
    write_csv(
        output_dir / "routes.csv",
        ["route_id", "transport_mode", "depot_id", "route_name", "line_length_km", "planned_runtime_min"],
        [
            {
                "route_id": route.route_id,
                "transport_mode": route.transport_mode,
                "depot_id": route.depot_id,
                "route_name": route.route_name,
                "line_length_km": route.line_length_km,
                "planned_runtime_min": route.planned_runtime_min,
            }
            for route in routes
        ],
    )
    write_csv(
        output_dir / "planned_trips.csv",
        [
            "planned_trip_id",
            "service_date",
            "route_id",
            "transport_mode",
            "depot_id",
            "planned_start_ts",
            "planned_end_ts",
            "planned_runtime_min",
            "planned_distance_km",
        ],
        planned_trip_rows,
    )
    write_csv(
        output_dir / "trip_events.csv",
        [
            "event_id",
            "planned_trip_id",
            "event_type",
            "event_ts",
            "vehicle_id",
            "route_id",
            "service_date",
            "delay_min",
            "reason_code",
        ],
        trip_event_rows,
    )
    write_csv(
        output_dir / "telemetry_daily.csv",
        [
            "vehicle_id",
            "service_date",
            "mileage_km",
            "energy_kwh",
            "runtime_min",
            "idle_min",
            "charging_sessions_count",
        ],
        telemetry_rows,
    )
    write_csv(
        output_dir / "maintenance_events.csv",
        [
            "maintenance_event_id",
            "vehicle_id",
            "event_start_ts",
            "event_end_ts",
            "maintenance_type",
            "severity",
            "source_system",
        ],
        maintenance_rows,
    )
    write_csv(
        output_dir / "weather_daily.csv",
        [
            "service_date",
            "avg_temp_c",
            "precipitation_mm",
            "wind_mps",
            "severe_weather_flag",
            "condition_code",
        ],
        weather_rows,
    )

    return {
        "vehicles": len(vehicles),
        "routes": len(routes),
        "planned_trips": len(planned_trip_rows),
        "trip_events": len(trip_event_rows),
        "telemetry_daily": len(telemetry_rows),
        "maintenance_events": len(maintenance_rows),
        "weather_daily": len(weather_rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic urban mobility source datasets.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "generated" / "sample_run",
        help="Output directory for generated CSV files.",
    )
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        default=date(2026, 2, 1),
        help="Start date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Number of service days to generate.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for deterministic output.",
    )
    args = parser.parse_args()

    summary = generate_dataset(args.output_dir, args.start_date, args.days, args.seed)
    print("Synthetic data generated:")
    for name, count in summary.items():
        print(f"- {name}: {count}")
    print(f"Output directory: {args.output_dir}")


if __name__ == "__main__":
    main()
