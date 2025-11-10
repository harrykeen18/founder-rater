"""CSV export utility for founder profiles."""
import pandas as pd
import logging
import os
from typing import List
from src.config import Config
from src.data_models import FounderProfile

logger = logging.getLogger(__name__)


class CSVExporter:
    """Handle CSV export with incremental saves."""

    def __init__(self, output_path: str = None):
        self.output_path = output_path or Config.OUTPUT_CSV
        self._ensure_data_dir()

    def _ensure_data_dir(self):
        """Ensure the data directory exists."""
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

    def save_profile(self, profile: FounderProfile):
        """Save a single profile incrementally to CSV."""
        try:
            # Convert profile to dict
            profile_dict = profile.to_csv_dict()

            # Convert to DataFrame
            df = pd.DataFrame([profile_dict])

            # Check if file exists
            if os.path.exists(self.output_path):
                # Append without header with explicit quoting
                df.to_csv(self.output_path, mode='a', header=False, index=False,
                         quoting=1, escapechar='\\')  # QUOTE_ALL
            else:
                # Create new file with header with explicit quoting
                df.to_csv(self.output_path, mode='w', header=True, index=False,
                         quoting=1, escapechar='\\')  # QUOTE_ALL

            logger.info(f"Saved profile to CSV: {profile.name}")

        except Exception as e:
            logger.error(f"Error saving profile to CSV: {e}", exc_info=True)

    def save_profiles(self, profiles: List[FounderProfile]):
        """Save multiple profiles to CSV."""
        try:
            if not profiles:
                logger.warning("No profiles to save")
                return

            # Convert all profiles to dicts
            profile_dicts = [p.to_csv_dict() for p in profiles]

            # Create DataFrame
            df = pd.DataFrame(profile_dicts)

            # Save to CSV with header and explicit quoting
            df.to_csv(self.output_path, index=False, header=True, quoting=1, escapechar='\\')
            logger.info(f"Saved {len(profiles)} profiles to {self.output_path}")

        except Exception as e:
            logger.error(f"Error saving profiles to CSV: {e}", exc_info=True)

    def sort_by_score(self):
        """Sort the CSV file by overall_score descending."""
        try:
            if not os.path.exists(self.output_path):
                logger.warning("CSV file does not exist, cannot sort")
                return

            # Read CSV with explicit quoting
            df = pd.read_csv(self.output_path, quoting=1, escapechar='\\')

            if 'overall_score' not in df.columns:
                logger.warning("overall_score column not found, cannot sort")
                return

            # Sort by overall_score descending
            df_sorted = df.sort_values('overall_score', ascending=False)

            # Save back to CSV with header and explicit quoting
            df_sorted.to_csv(self.output_path, index=False, header=True, quoting=1, escapechar='\\')
            logger.info(f"Sorted CSV by overall_score: {self.output_path}")

        except Exception as e:
            logger.error(f"Error sorting CSV: {e}", exc_info=True)

    def get_profile_count(self) -> int:
        """Get the number of profiles already in the CSV."""
        try:
            if os.path.exists(self.output_path):
                df = pd.read_csv(self.output_path, quoting=1, escapechar='\\')
                return len(df)
            return 0
        except:
            return 0
