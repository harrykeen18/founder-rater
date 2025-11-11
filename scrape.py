#!/usr/bin/env python3
"""Scrape YC Cofounder Matching profiles and save to JSON (no rating)."""
import logging
import sys
import os
from datetime import datetime

from src.config import Config
from src.scraper import YCCofounderScraper
from src.json_storage import JSONStorage


def setup_logging():
    """Set up logging configuration."""
    os.makedirs(Config.LOGS_DIR, exist_ok=True)

    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )

    file_handler = logging.FileHandler(Config.LOG_FILE)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


def print_banner():
    """Print welcome banner."""
    print("\n" + "=" * 70)
    print("  YC FOUNDER MATCHING - PROFILE SCRAPER")
    print("=" * 70)
    print(f"  Output: {Config.PROFILES_JSON}")
    print(f"  Max Profiles: {Config.MAX_PROFILES}")
    print("=" * 70 + "\n")


def print_profile_summary(profile_num: int, total: int, profile):
    """Print a summary of the scraped profile."""
    print(f"\n{'─' * 70}")
    print(f"Profile #{profile_num}/{total}")
    print(f"{'─' * 70}")
    print(f"Name:        {profile.name}")
    print(f"Location:    {profile.location or 'N/A'}")
    print(f"Age:         {profile.age or 'N/A'}")
    print(f"Education:   {(profile.education[:60] + '...') if profile.education and len(profile.education) > 60 else (profile.education or 'N/A')}")
    print(f"Employment:  {(profile.employment[:60] + '...') if profile.employment and len(profile.employment) > 60 else (profile.employment or 'N/A')}")
    print(f"URL:         {profile.profile_url}")
    print(f"{'─' * 70}\n")


def main():
    """Main execution function."""
    setup_logging()
    logger = logging.getLogger(__name__)

    print_banner()

    # Initialize components
    logger.info("Initializing components...")
    scraper = YCCofounderScraper()
    storage = JSONStorage()

    # Check how many profiles already scraped
    existing_count = storage.get_profile_count()
    if existing_count > 0:
        print(f"📊 Found {existing_count} existing profiles in {Config.PROFILES_JSON}")
        print("   New profiles will be added to the existing data.\n")

    try:
        # Start browser
        scraper.start(headless=False)

        # Wait for manual login
        scraper.wait_for_manual_login()

        # Start scraping
        print("\n🚀 Starting to scrape profiles...\n")
        profile_count = 0
        max_profiles = Config.MAX_PROFILES
        previous_url = None

        for i in range(max_profiles):
            # Check if more profiles available
            if not scraper.has_more_profiles():
                logger.info("No more profiles available")
                print("\n✅ No more profiles available. Scraping complete!")
                break

            # Ensure we're on a different profile than before
            if previous_url:
                # Wait for URL to actually change from previous profile
                url_changed = False
                for attempt in range(30):  # Try for up to 15 seconds
                    import time
                    time.sleep(0.5)
                    current_url = scraper.page.url
                    if current_url != previous_url:
                        url_changed = True
                        logger.debug(f"URL changed to: {current_url}")
                        break

                if not url_changed:
                    # URL didn't change - check if we're at the end
                    if not scraper.has_more_profiles():
                        logger.info("No more profiles available (URL didn't change)")
                        print("\n✅ No more profiles available. Scraping complete!")
                        break
                    else:
                        logger.error(f"URL did not change from {previous_url} but profiles seem available")
                        print(f"\n⚠️  Page navigation issue. Stopping to avoid duplicates.")
                        break

            # Now extract from the confirmed new profile
            profile = scraper.extract_profile_data()

            if not profile:
                logger.warning(f"Failed to extract profile {i + 1}, skipping")
                # Try to skip anyway
                scraper.click_skip()
                scraper._random_delay()
                continue

            profile_count += 1

            # Save to JSON incrementally
            storage.save_profile(profile)

            # Print summary
            print_profile_summary(profile_count, max_profiles, profile)

            # Store current URL for next iteration's comparison
            previous_url = scraper.page.url

            # Skip to next profile
            if not scraper.click_skip():
                logger.warning("Could not skip to next profile")
                print("⚠️  Could not navigate to next profile. Stopping.")
                break

            # Random delay
            scraper._random_delay()

            # Wait for page load
            try:
                scraper.page.wait_for_load_state("networkidle", timeout=10000)
            except:
                logger.debug("Timeout waiting for page load")

            # URL change verification will happen at the start of next iteration

        # Print final summary
        total_count = storage.get_profile_count()
        print("\n" + "=" * 70)
        print("  SCRAPING COMPLETE!")
        print("=" * 70)
        print(f"  Profiles scraped this session: {profile_count}")
        print(f"  Total profiles in storage: {total_count}")
        print(f"  Saved to: {Config.PROFILES_JSON}")
        print(f"  Log file: {Config.LOG_FILE}")
        print("=" * 70)
        print(f"\n  Next step: Run 'python rate.py' to rate all profiles\n")

        logger.info(f"Scraping complete. Session count: {profile_count}, Total: {total_count}")

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Progress saved.")
        logger.info("Interrupted by user")
        total_count = storage.get_profile_count()
        print(f"✅ {total_count} profiles saved to: {Config.PROFILES_JSON}\n")

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print(f"\n❌ Error: {e}")
        print(f"Check log file for details: {Config.LOG_FILE}\n")

    finally:
        # Clean up
        scraper.close()
        logger.info("Browser closed")


if __name__ == "__main__":
    main()
