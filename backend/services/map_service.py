"""Map service interface definitions.

This module defines an anti-corruption layer contract for map providers.
Concrete implementations (e.g. AMap) should implement ``IMapService``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional, Sequence, TypedDict

import requests

from amap import AmapService


class GeoPoint(TypedDict):
    """Geographic coordinate in longitude/latitude."""

    longitude: float
    latitude: float


@dataclass(frozen=True)
class Coordinate:
    """Immutable coordinate value object."""

    longitude: float
    latitude: float

    @classmethod
    def from_point(cls, point: Mapping[str, Any] | "Coordinate" | GeoPoint) -> "Coordinate":
        """Build a coordinate from a mapping or an existing coordinate."""
        if isinstance(point, Coordinate):
            return point

        return cls(
            longitude=float(point["longitude"]),
            latitude=float(point["latitude"]),
        )

    def to_tuple(self) -> tuple[float, float]:
        """Return the coordinate as a longitude/latitude tuple."""
        return self.longitude, self.latitude

    def as_dict(self) -> GeoPoint:
        """Return a dict representation for legacy call sites."""
        return {
            "longitude": self.longitude,
            "latitude": self.latitude,
        }


class GeocodeResult(GeoPoint, total=False):
    """Result payload for forward geocoding."""

    formatted_address: str
    province: str
    city: str
    district: str
    adcode: str


class ReverseGeocodeResult(GeoPoint, total=False):
    """Result payload for reverse geocoding."""

    formatted_address: str
    province: str
    city: str
    district: str
    adcode: str
    township: str
    street: str
    number: str


class RoutePlanResult(TypedDict, total=False):
    """Route planning response."""

    distance: float
    duration: int
    tolls: float
    traffic_lights: int
    path: list[list[float]]
    raw: dict[str, Any]


class NearbySearchItem(GeoPoint, total=False):
    """Single place entry returned by nearby search."""

    id: str
    name: str
    address: str
    distance: float
    category: str
    raw: dict[str, Any]


class IMapService(ABC):
    """Map provider contract used by domain services.

    The interface intentionally hides third-party SDK details to keep
    business modules decoupled from vendor-specific fields.
    """

    @abstractmethod
    def geocode(self, address: str, city: Optional[str] = None) -> Optional[GeocodeResult]:
        """Convert a textual address into coordinates."""

    @abstractmethod
    def reverse_geocode(self, longitude: float, latitude: float) -> Optional[ReverseGeocodeResult]:
        """Convert coordinates into human-readable address information."""

    @abstractmethod
    def calculate_distance(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        *,
        use_driving_distance: bool = True,
    ) -> Optional[float]:
        """Calculate distance in meters between two points."""

    @abstractmethod
    def plan_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        *,
        waypoints: Optional[Sequence[GeoPoint]] = None,
    ) -> Optional[RoutePlanResult]:
        """Plan a route between origin and destination."""

    @abstractmethod
    def search_nearby(
        self,
        center: GeoPoint,
        *,
        keyword: Optional[str] = None,
        radius: int = 5000,
        limit: int = 20,
    ) -> list[NearbySearchItem]:
        """Search nearby places around the center point."""


class AMapAdapter(IMapService):
    """AMap implementation for the map anti-corruption layer."""

    REVERSE_GEOCODE_URL = "https://restapi.amap.com/v3/geocode/regeo"
    PLACE_AROUND_URL = "https://restapi.amap.com/v3/place/around"
    MAX_DISTANCE_RETRIES = 3

    @staticmethod
    def _to_coordinate(point: Mapping[str, Any] | Coordinate | GeoPoint) -> Coordinate:
        """Normalize a point payload into a Coordinate value object."""
        return Coordinate.from_point(point)

    @staticmethod
    def _to_tuple(point: Mapping[str, Any] | Coordinate | GeoPoint) -> tuple[float, float]:
        """Convert a point payload into tuple(lon, lat)."""
        return Coordinate.from_point(point).to_tuple()

    @staticmethod
    def _haversine_distance(origin: tuple[float, float], destination: tuple[float, float]) -> float:
        """Calculate local straight-line distance as a degradation strategy."""
        return AmapService.calculate_distance_haversine(
            origin[0],
            origin[1],
            destination[0],
            destination[1],
        )

    def _retry_distance_api(self, request_fn: Callable[[], Optional[float]]) -> Optional[float]:
        """Retry distance API call up to MAX_DISTANCE_RETRIES times."""
        for _ in range(self.MAX_DISTANCE_RETRIES):
            try:
                distance = request_fn()
                if distance is not None:
                    return distance
            except Exception:
                continue
        return None

    def geocode(self, address: str, city: Optional[str] = None) -> Optional[GeocodeResult]:
        """Resolve text address into coordinates using AMap geocoding."""
        result = AmapService.geocode_address(address=address, city=city)
        if not result:
            return None

        return {
            "longitude": float(result["longitude"]),
            "latitude": float(result["latitude"]),
            "formatted_address": result.get("formatted_address", ""),
            "province": result.get("province", ""),
            "city": result.get("city", ""),
            "district": result.get("district", ""),
            "adcode": result.get("adcode", ""),
        }

    def reverse_geocode(self, longitude: float, latitude: float) -> Optional[ReverseGeocodeResult]:
        """Resolve coordinates into a human-readable address using AMap."""
        try:
            params: dict[str, Any] = {
                "key": AmapService.get_api_key(),
                "location": f"{longitude},{latitude}",
                "output": "json",
                "extensions": "base",
            }

            secret = AmapService.get_api_secret()
            if secret:
                params["sig"] = AmapService.generate_signature(params, secret)

            response = requests.get(self.REVERSE_GEOCODE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data.get("status") != "1" or not data.get("regeocode"):
                return None

            regeocode = data.get("regeocode", {})
            address_component = regeocode.get("addressComponent", {})
            street_number = address_component.get("streetNumber", {})

            return {
                "longitude": float(longitude),
                "latitude": float(latitude),
                "formatted_address": regeocode.get("formatted_address", ""),
                "province": address_component.get("province", ""),
                "city": address_component.get("city", ""),
                "district": address_component.get("district", ""),
                "adcode": address_component.get("adcode", ""),
                "township": address_component.get("township", ""),
                "street": street_number.get("street", ""),
                "number": street_number.get("number", ""),
            }
        except Exception:
            return None

    def calculate_distance(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        *,
        use_driving_distance: bool = True,
    ) -> Optional[float]:
        """Calculate distance between two points in meters."""
        origin_coordinate = self._to_coordinate(origin)
        destination_coordinate = self._to_coordinate(destination)
        origin_tuple = origin_coordinate.to_tuple()
        destination_tuple = destination_coordinate.to_tuple()

        if use_driving_distance:
            distance = self._retry_distance_api(
                lambda: AmapService.calculate_distance_api(
                    origin_tuple,
                    destination_tuple,
                    distance_type=1,
                )
            )
            if distance is not None:
                return distance
            return self._haversine_distance(origin_tuple, destination_tuple)

        return self._haversine_distance(origin_tuple, destination_tuple)

    def plan_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        *,
        waypoints: Optional[Sequence[GeoPoint]] = None,
    ) -> Optional[RoutePlanResult]:
        """Plan a driving route between two points using AMap."""
        origin_coordinate = self._to_coordinate(origin)
        destination_coordinate = self._to_coordinate(destination)
        origin_tuple = origin_coordinate.to_tuple()
        destination_tuple = destination_coordinate.to_tuple()
        waypoint_tuples = [self._to_tuple(item) for item in waypoints] if waypoints else None

        result = AmapService.get_driving_route(
            origin=origin_tuple,
            destination=destination_tuple,
            waypoints=waypoint_tuples,
        )
        if not result:
            return None

        return {
            "distance": float(result.get("distance", 0)),
            "duration": int(result.get("duration", 0)),
            "path": result.get("path", []),
            "raw": result,
        }

    def search_nearby(
        self,
        center: GeoPoint,
        *,
        keyword: Optional[str] = None,
        radius: int = 5000,
        limit: int = 20,
    ) -> list[NearbySearchItem]:
        """Search nearby POIs around center point using AMap place API."""
        try:
            center_coordinate = self._to_coordinate(center)
            center_tuple = center_coordinate.to_tuple()
            params: dict[str, Any] = {
                "key": AmapService.get_api_key(),
                "location": f"{center_tuple[0]},{center_tuple[1]}",
                "radius": max(1, int(radius)),
                "offset": max(1, min(int(limit), 25)),
                "page": 1,
                "extensions": "base",
                "output": "json",
            }

            if keyword:
                params["keywords"] = keyword

            secret = AmapService.get_api_secret()
            if secret:
                params["sig"] = AmapService.generate_signature(params, secret)

            response = requests.get(self.PLACE_AROUND_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data.get("status") != "1":
                return []

            pois = data.get("pois", []) or []
            items: list[NearbySearchItem] = []

            for poi in pois[:limit]:
                location = poi.get("location", "")
                if not location or "," not in location:
                    continue

                lon_str, lat_str = location.split(",", 1)
                try:
                    lon = float(lon_str)
                    lat = float(lat_str)
                except ValueError:
                    continue

                distance = poi.get("distance")
                parsed_distance: float = float(distance) if distance not in (None, "") else 0.0

                items.append(
                    {
                        "id": str(poi.get("id", "")),
                        "name": poi.get("name", ""),
                        "address": poi.get("address", ""),
                        "distance": parsed_distance,
                        "category": poi.get("type", ""),
                        "longitude": lon,
                        "latitude": lat,
                        "raw": poi,
                    }
                )

            return items
        except Exception:
            return []
