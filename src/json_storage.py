"""JSON storage for founder profiles."""
import json
import logging
import os
from typing import List, Optional
from dataclasses import asdict
from src.config import Config
from src.data_models import FounderProfile, FounderRating

logger = logging.getLogger(__name__)


class JSONStorage:
    """Handle JSON storage for founder profiles."""

    def __init__(self, json_path: str = None):
        self.json_path = json_path or Config.PROFILES_JSON
        self._ensure_data_dir()

    def _ensure_data_dir(self):
        """Ensure the data directory exists."""
        os.makedirs(os.path.dirname(self.json_path), exist_ok=True)

    def save_profile(self, profile: FounderProfile):
        """Save a single profile incrementally to JSON."""
        try:
            # Load existing profiles
            profiles = self.load_profiles()

            # Convert profile to dict
            profile_dict = self._profile_to_dict(profile)

            # Check if profile already exists (by URL) and update it
            existing_index = None
            for i, p in enumerate(profiles):
                if p.get("profile_url") == profile.profile_url:
                    existing_index = i
                    break

            if existing_index is not None:
                profiles[existing_index] = profile_dict
                logger.info(f"Updated existing profile: {profile.name}")
            else:
                profiles.append(profile_dict)
                logger.info(f"Added new profile: {profile.name}")

            # Save back to JSON
            with open(self.json_path, 'w', encoding='utf-8') as f:
                json.dump(profiles, f, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Error saving profile to JSON: {e}", exc_info=True)

    def load_profiles(self) -> List[dict]:
        """Load all profiles from JSON."""
        try:
            if os.path.exists(self.json_path):
                with open(self.json_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    # Handle empty file
                    if not content:
                        logger.warning("JSON file is empty, initializing with empty array")
                        return []
                    return json.loads(content)
            return []
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error, file may be corrupted: {e}")
            # Backup corrupted file
            if os.path.exists(self.json_path):
                backup_path = f"{self.json_path}.backup"
                os.rename(self.json_path, backup_path)
                logger.warning(f"Corrupted JSON backed up to {backup_path}, starting fresh")
            return []
        except Exception as e:
            logger.error(f"Error loading profiles from JSON: {e}", exc_info=True)
            return []

    def get_profile_by_url(self, url: str) -> Optional[dict]:
        """Retrieve a specific profile by URL."""
        profiles = self.load_profiles()
        for profile in profiles:
            if profile.get("profile_url") == url:
                return profile
        return None

    def update_profile_rating(self, url: str, rating: FounderRating):
        """Add/update rating for an existing profile."""
        try:
            profiles = self.load_profiles()

            # Find and update the profile
            updated = False
            for profile in profiles:
                if profile.get("profile_url") == url:
                    # Convert rating to dict
                    rating_dict = rating.model_dump()
                    profile["rating"] = rating_dict
                    updated = True
                    logger.info(f"Updated rating for profile: {url}")
                    break

            if not updated:
                logger.warning(f"Profile not found for URL: {url}")
                return

            # Save back to JSON
            with open(self.json_path, 'w', encoding='utf-8') as f:
                json.dump(profiles, f, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Error updating profile rating: {e}", exc_info=True)

    def get_profile_count(self) -> int:
        """Get the number of profiles in storage."""
        return len(self.load_profiles())

    def get_unrated_profiles(self) -> List[dict]:
        """Get all profiles that don't have a rating."""
        profiles = self.load_profiles()
        return [p for p in profiles if p.get("rating") is None]

    def _profile_to_dict(self, profile: FounderProfile) -> dict:
        """Convert FounderProfile to dictionary."""
        profile_dict = asdict(profile)

        # Convert rating if present
        if profile.rating:
            profile_dict["rating"] = profile.rating.model_dump()

        return profile_dict

    def dict_to_profile(self, profile_dict: dict) -> FounderProfile:
        """Convert dictionary back to FounderProfile."""
        # Extract rating if present
        rating_data = profile_dict.pop("rating", None)
        rating = None
        if rating_data:
            rating = FounderRating.model_validate(rating_data)

        # Create profile
        profile = FounderProfile(
            rating=rating,
            **profile_dict
        )

        return profile
