#!/usr/bin/env python3
"""Main entry point for YC Founder Matching scraper and rating bot."""
import logging
import sys
import os
from datetime import datetime

from src.config import Config
from src.scraper import YCCofounderScraper
from src.rating_engine import RatingEngine
from src.csv_exporter import CSVExporter


def setup_logging():
    """Set up logging configuration."""
    # Ensure logs directory exists
    os.makedirs(Config.LOGS_DIR, exist_ok=True)

    # Create formatters
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )

    # File handler
    file_handler = logging.FileHandler(Config.LOG_FILE)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


def print_banner():
    """Print welcome banner."""
    print("\n" + "=" * 70)
    print("  YC FOUNDER MATCHING - AUTOMATED SCRAPER & RATING BOT")
    print("=" * 70)
    print(f"  Ollama Server: {Config.OLLAMA_BASE_URL}")
    print(f"  Model: {Config.OLLAMA_MODEL}")
    print(f"  Output: {Config.OUTPUT_CSV}")
    print(f"  Max Profiles: {Config.MAX_PROFILES}")
    print("=" * 70 + "\n")


def print_profile_summary(profile_num: int, profile, rating):
    """Print a summary of the scraped and rated profile."""
    print(f"\n{'─' * 70}")
    print(f"Profile #{profile_num}")
    print(f"{'─' * 70}")
    print(f"Name:        {profile.name}")
    print(f"Location:    {profile.location or 'N/A'}")
    print(f"Age:         {profile.age or 'N/A'}")
    print(f"URL:         {profile.profile_url}")

    if rating:
        print(f"\n🎯 MATCH SCORE: {rating.overall_score}/100")
        print(f"   ├─ Technical Role:      {rating.technical_role}/25")
        print(f"   ├─ Startup Experience:  {rating.startup_experience}/20")
        print(f"   ├─ Accomplishment:      {rating.accomplishment_quality}/20")
        print(f"   ├─ CEO Fit:             {rating.ceo_fit}/20")
        print(f"   └─ Commitment:          {rating.commitment_level}/15")

        if rating.key_strengths:
            print(f"\n✅ Strengths: {', '.join(rating.key_strengths)}")
        if rating.concerns:
            print(f"⚠️  Concerns: {', '.join(rating.concerns)}")

        print(f"\n💭 {rating.reasoning}")
    else:
        print("\n❌ Rating failed")

    print(f"{'─' * 70}\n")


def main():
    """Main execution function."""
    setup_logging()
    logger = logging.getLogger(__name__)

    print_banner()

    # Validate configuration
    try:
        Config.validate()
        logger.info("Configuration validated successfully")
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        print(f"\n❌ Error: {e}")
        print("\nPlease create a .env file with your Ollama API key.")
        print("You can copy .env.example and fill in your values.\n")
        sys.exit(1)

    # Initialize components
    logger.info("Initializing components...")
    scraper = YCCofounderScraper()
    rating_engine = RatingEngine()
    csv_exporter = CSVExporter()

    try:
        # Start browser
        scraper.start(headless=False)

        # Wait for manual login
        scraper.wait_for_manual_login()

        # Start scraping
        print("\n🚀 Starting to scrape and rate profiles...\n")
        profile_count = 0
        max_profiles = Config.MAX_PROFILES

        for i in range(max_profiles):
            # Check if more profiles available
            if not scraper.has_more_profiles():
                logger.info("No more profiles available")
                print("\n✅ No more profiles available. Scraping complete!")
                break

            # Extract profile
            profile = scraper.extract_profile_data()

            if not profile:
                logger.warning(f"Failed to extract profile {i + 1}, skipping")
                # Try to skip anyway
                scraper.click_skip()
                scraper._random_delay()
                continue

            profile_count += 1

            # Rate profile
            rating = rating_engine.rate_profile(profile)
            profile.rating = rating

            # Save to CSV incrementally
            csv_exporter.save_profile(profile)

            # Print summary
            print_profile_summary(profile_count, profile, rating)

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

        # Sort final CSV by score
        print("\n📊 Sorting results by match score...")
        csv_exporter.sort_by_score()

        # Print final summary
        print("\n" + "=" * 70)
        print("  SCRAPING COMPLETE!")
        print("=" * 70)
        print(f"  Total profiles scraped: {profile_count}")
        print(f"  Results saved to: {Config.OUTPUT_CSV}")
        print(f"  Log file: {Config.LOG_FILE}")
        print("=" * 70 + "\n")

        logger.info(f"Scraping complete. Total profiles: {profile_count}")

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Saving progress...")
        logger.info("Interrupted by user")
        csv_exporter.sort_by_score()
        print(f"✅ Progress saved to: {Config.OUTPUT_CSV}\n")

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
