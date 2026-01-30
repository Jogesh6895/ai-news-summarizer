"""
Location Service Module

This module provides geolocation capabilities to detect user's location
using IP-based geolocation. It includes caching to minimize API calls.
"""

import json
import os
from typing import Dict, Optional, Tuple
from pathlib import Path
import geocoder

from config import get_settings
from utils.logger import get_logger


logger = get_logger(__name__)


class LocationService:
    """
    LocationService class for detecting and managing user location.

    This class uses IP-based geolocation to detect the user's city, state,
    and coordinates. It caches location data to minimize API calls and
    provides fallback defaults if geolocation fails.

    Attributes:
        cache_file: Path to location cache file
        cache: In-memory location cache
        settings: Application configuration settings
    """

    # Default fallback location (New York)
    DEFAULT_LOCATION = {
        "city": "New York",
        "state": "NY",
        "country": "US",
        "lat": 40.7128,
        "lng": -74.0060,
    }

    def __init__(self, cache_file: Optional[str] = None):
        """
        Initialize the LocationService with caching.

        Args:
            cache_file: Optional path to cache file (default: config/location_cache.json)
        """
        self.settings = get_settings().get_config()

        # Set cache file path
        if cache_file is None:
            self.cache_file = self.settings.config_dir / "location_cache.json"
        else:
            self.cache_file = Path(cache_file)

        # Initialize cache
        self.cache: Dict = {}
        self._load_cache()

        logger.info("LocationService initialized")

    def _load_cache(self):
        """Load location cache from file."""
        try:
            if self.cache_file.exists():
                with open(self.cache_file, "r") as f:
                    self.cache = json.load(f)
                logger.debug(f"Loaded location cache from {self.cache_file}")
            else:
                logger.debug("No location cache found, starting fresh")
        except Exception as e:
            logger.warning(f"Error loading location cache: {str(e)}")
            self.cache = {}

    def _save_cache(self):
        """Save location cache to file."""
        try:
            # Ensure directory exists
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)

            with open(self.cache_file, "w") as f:
                json.dump(self.cache, f, indent=2)

            logger.debug(f"Saved location cache to {self.cache_file}")
        except Exception as e:
            logger.error(f"Error saving location cache: {str(e)}")

    def detect_location(self) -> Optional[Dict]:
        """
        Detect location using IP geolocation.

        Uses the geocoder library to detect location based on IP address.

        Returns:
            Location dictionary with city, state, country, lat, lng
            or None if detection fails
        """
        try:
            logger.info("Detecting location via IP geolocation")

            # Get location from IP
            g = geocoder.ip("me")

            if g.ok:
                location = {
                    "city": g.city or "Unknown",
                    "state": g.state or "Unknown",
                    "country": g.country or "US",
                    "lat": g.lat or 0.0,
                    "lng": g.lng or 0.0,
                }

                logger.info(
                    f"Location detected: {location['city']}, {location['state']}"
                )

                # Cache the location
                self.cache["last_location"] = location
                self._save_cache()

                return location
            else:
                logger.warning("Geolocation failed: geocoder returned not OK")
                return None

        except Exception as e:
            logger.error(f"Error detecting location: {str(e)}")
            return None

    def get_location(self, use_cache: bool = True) -> Dict:
        """
        Get user location with caching support.

        This method attempts to detect location via IP geolocation.
        If that fails, it returns cached location if available.
        Otherwise, returns the default location.

        Args:
            use_cache: Whether to use cached location if detection fails

        Returns:
            Location dictionary with city, state, country, lat, lng
        """
        # Try to detect location
        detected_location = self.detect_location()

        if detected_location:
            return detected_location

        # Fall back to cached location
        if use_cache and "last_location" in self.cache:
            logger.info("Using cached location")
            return self.cache["last_location"]

        # Fall back to default
        logger.warning("Using default location (geolocation unavailable)")
        return self.DEFAULT_LOCATION.copy()

    def set_manual_location(
        self,
        city: str,
        state: str,
        country: str = "US",
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> Dict:
        """
                Manually set location.

                Useful when user wants to specify a location different from
        their current IP location.

                Args:
                    city: City name
                    state: State/Province code
                    country: Country code (default: US)
                    lat: Optional latitude
                    lng: Optional longitude

                Returns:
                    Location dictionary
        """
        location = {
            "city": city,
            "state": state,
            "country": country,
            "lat": lat or 0.0,
            "lng": lng or 0.0,
        }

        # Cache the manual location
        self.cache["last_location"] = location
        self._save_cache()

        logger.info(f"Manual location set: {city}, {state}")

        return location

    def get_cached_location(self) -> Optional[Dict]:
        """
        Get last cached location without detection.

        Returns:
            Cached location dictionary or None if not available
        """
        return self.cache.get("last_location")

    def clear_cache(self):
        """Clear location cache."""
        self.cache = {}
        if self.cache_file.exists():
            try:
                self.cache_file.unlink()
                logger.info("Location cache cleared")
            except Exception as e:
                logger.error(f"Error clearing cache: {str(e)}")

    def is_location_valid(self, location: Dict) -> bool:
        """
        Check if a location dictionary is valid.

        Args:
            location: Location dictionary to validate

        Returns:
            True if location has required fields
        """
        required_fields = ["city", "state"]
        return all(
            location.get(field) and location[field] != "Unknown"
            for field in required_fields
        )
