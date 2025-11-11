#!/usr/bin/env python3
"""Rate YC Cofounder profiles using LLM and export to CSV."""
import logging
import sys
import os
import argparse
from typing import List

from src.config import Config
from src.json_storage import JSONStorage
from src.rating_engine import RatingEngine
from src.csv_exporter import CSVExporter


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


def print_banner(mode: str):
    """Print welcome banner."""
    print("\n" + "=" * 70)
    print("  YC FOUNDER MATCHING - PROFILE RATING ENGINE")
    print("=" * 70)
    print(f"  Mode: {mode}")
    print(f"  Input: {Config.PROFILES_JSON}")
    print(f"  Output: {Config.RATED_CSV}")
    print(f"  Model: {Config.OLLAMA_MODEL}")
    print("=" * 70 + "\n")


def print_rating_summary(profile_num: int, total: int, profile, rating):
    """Print a summary of the rated profile."""
    print(f"\n{'─' * 70}")
    print(f"Profile #{profile_num}/{total}")
    print(f"{'─' * 70}")
    print(f"Name:        {profile['name']}")
    print(f"Location:    {profile.get('location', 'N/A')}")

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


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Rate YC Cofounder profiles using LLM',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python rate.py                    # Rate all unrated profiles
  python rate.py --force            # Re-rate ALL profiles
  python rate.py --ids "url1,url2"  # Re-rate specific profile URLs
        """
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help='Re-rate ALL profiles, even those already rated'
    )

    parser.add_argument(
        '--ids',
        type=str,
        help='Comma-separated list of profile URLs to re-rate'
    )

    return parser.parse_args()


def main():
    """Main execution function."""
    args = parse_args()
    setup_logging()
    logger = logging.getLogger(__name__)

    # Determine mode
    if args.ids:
        mode = f"Re-rating {len(args.ids.split(','))} specific profiles"
    elif args.force:
        mode = "Re-rating ALL profiles (forced)"
    else:
        mode = "Rating unrated profiles only"

    print_banner(mode)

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
    storage = JSONStorage()
    rating_engine = RatingEngine()
    csv_exporter = CSVExporter(output_path=Config.RATED_CSV)

    # Load profiles
    all_profiles = storage.load_profiles()

    if not all_profiles:
        print(f"\n❌ No profiles found in {Config.PROFILES_JSON}")
        print(f"   Run 'python scrape.py' first to scrape profiles.\n")
        sys.exit(1)

    print(f"📊 Loaded {len(all_profiles)} total profiles from storage\n")

    # Determine which profiles to rate
    profiles_to_rate = []

    if args.ids:
        # Rate specific profile URLs
        urls = [url.strip() for url in args.ids.split(',')]
        for url in urls:
            profile = storage.get_profile_by_url(url)
            if profile:
                profiles_to_rate.append(profile)
            else:
                print(f"⚠️  Warning: Profile not found: {url}")

        if not profiles_to_rate:
            print("\n❌ None of the specified profile URLs were found.\n")
            sys.exit(1)

    elif args.force:
        # Rate all profiles
        profiles_to_rate = all_profiles
        print("🔄 Force mode: Re-rating ALL profiles\n")

    else:
        # Rate only unrated profiles
        profiles_to_rate = storage.get_unrated_profiles()
        if not profiles_to_rate:
            print("✅ All profiles are already rated!")
            print(f"   Use --force to re-rate all profiles")
            print(f"   Use --ids \"url1,url2\" to re-rate specific profiles\n")
            sys.exit(0)

        print(f"📝 Found {len(profiles_to_rate)} unrated profiles\n")

    # Rate profiles
    try:
        print("🚀 Starting rating process...\n")
        rated_count = 0

        for i, profile_dict in enumerate(profiles_to_rate):
            # Convert dict to FounderProfile object
            profile = storage.dict_to_profile(profile_dict)

            # Rate the profile
            rating = rating_engine.rate_profile(profile)

            if rating:
                # Update the profile in storage with the rating
                storage.update_profile_rating(profile.profile_url, rating)
                rated_count += 1

                # Print summary
                print_rating_summary(i + 1, len(profiles_to_rate), profile_dict, rating)
            else:
                logger.warning(f"Failed to rate profile: {profile.name}")
                print(f"⚠️  Failed to rate: {profile.name}\n")

        # Export all profiles (rated and unrated) to CSV
        print("\n💾 Exporting rated profiles to CSV...\n")

        # Reload all profiles (now with updated ratings)
        all_profiles = storage.load_profiles()

        # Convert to FounderProfile objects for CSV export
        founder_profiles = []
        for profile_dict in all_profiles:
            try:
                founder_profile = storage.dict_to_profile(profile_dict)
                # Only include rated profiles in CSV
                if founder_profile.rating:
                    founder_profiles.append(founder_profile)
            except Exception as e:
                logger.error(f"Error converting profile: {e}")

        # Save to CSV
        csv_exporter.save_profiles(founder_profiles)

        # Sort by score
        csv_exporter.sort_by_score()

        # Print final summary
        total_rated = len(founder_profiles)
        print("\n" + "=" * 70)
        print("  RATING COMPLETE!")
        print("=" * 70)
        print(f"  Profiles rated this session: {rated_count}")
        print(f"  Total rated profiles: {total_rated}")
        print(f"  CSV output: {Config.RATED_CSV}")
        print(f"  JSON storage: {Config.PROFILES_JSON}")
        print("=" * 70 + "\n")

        logger.info(f"Rating complete. Session: {rated_count}, Total: {total_rated}")

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Progress saved to JSON.")
        logger.info("Interrupted by user")

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print(f"\n❌ Error: {e}")
        print(f"Check log file for details: {Config.LOG_FILE}\n")


if __name__ == "__main__":
    main()
