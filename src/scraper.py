"""Web scraper for YC Cofounder Matching using Playwright."""
import logging
import random
import time
from typing import Optional, List
from playwright.sync_api import sync_playwright, Page, Browser, TimeoutError
from src.config import Config
from src.data_models import FounderProfile

logger = logging.getLogger(__name__)


class YCCofounderScraper:
    """Scraper for YC Cofounder Matching profiles."""

    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None

    def start(self, headless: bool = False):
        """Start the browser with persistent context."""
        logger.info("Starting browser...")
        self.playwright = sync_playwright().start()

        # Launch browser in non-headless mode for manual login
        self.browser = self.playwright.chromium.launch(
            headless=headless,
            args=['--disable-blink-features=AutomationControlled']
        )

        # Create context with realistic settings
        context = self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        )

        self.page = context.new_page()
        logger.info("Browser started successfully")

    def wait_for_manual_login(self):
        """Navigate to YC and wait for user to log in manually."""
        logger.info("Navigating to YC Startup School...")
        self.page.goto("https://www.startupschool.org/cofounder-matching")

        print("\n" + "=" * 60)
        print("MANUAL LOGIN REQUIRED")
        print("=" * 60)
        print("Please log in to YC Startup School in the browser window.")
        print("Once you're logged in and can see the cofounder matching page,")
        print("press ENTER here to continue...")
        print("=" * 60 + "\n")

        input("Press ENTER when you're logged in and ready to start scraping: ")
        logger.info("User confirmed login, continuing...")

    def _random_delay(self):
        """Add random delay to avoid detection."""
        delay = random.uniform(Config.MIN_DELAY, Config.MAX_DELAY)
        logger.debug(f"Sleeping for {delay:.2f} seconds")
        time.sleep(delay)

    def extract_profile_data(self) -> Optional[FounderProfile]:
        """Extract profile data from the current page."""
        try:
            # Get current URL
            current_url = self.page.url
            logger.info(f"Extracting data from: {current_url}")

            # Wait for React content to load - wait for key elements
            try:
                # Wait for the main profile section to be visible
                self.page.wait_for_selector("h1", state="visible", timeout=5000)
                # Give React a moment to fully render
                time.sleep(0.5)
            except TimeoutError:
                logger.warning("Timeout waiting for profile to load")

            # Initialize profile with URL
            profile = FounderProfile(profile_url=current_url, name="Unknown")

            # Extract name - try multiple selectors
            try:
                name = self.page.locator("h1").first.inner_text(timeout=2000)
                if name:
                    profile.name = name.strip()
                    logger.debug(f"Extracted name: {profile.name}")
            except:
                logger.warning("Could not extract name")

            # Get all text near the top for location/age extraction
            try:
                # Try to get text from elements right after the h1 (name)
                # These typically contain age, location in grey text
                header_section = self.page.locator("h1").first.locator("xpath=following-sibling::*[1]")
                header_text = header_section.inner_text(timeout=2000)
                logger.debug(f"Header section text: {header_text}")

                import re

                # Extract age from header text (format: "25" or "25 years old")
                age_match = re.search(r'\b(\d{2})\b', header_text)
                if age_match:
                    profile.age = age_match.group(1)
                    logger.debug(f"Extracted age: {profile.age}")

                # Extract location (usually comes after age, contains city/country)
                # Look for patterns like "San Francisco, CA" or "London, UK"
                location_match = re.search(r'([A-Z][a-zA-Z\s]+,\s*[A-Z]{2,})', header_text)
                if location_match:
                    profile.location = location_match.group(1).strip()
                    logger.debug(f"Extracted location: {profile.location}")

            except Exception as e:
                logger.debug(f"Could not extract from header section: {e}")

            # Fallback: Extract age from entire page
            if not profile.age:
                try:
                    text_content = self.page.inner_text("body")
                    import re
                    age_match = re.search(r'\b(\d{2})\s*(?:years old|yo|y\.o\.|,)', text_content, re.IGNORECASE)
                    if age_match:
                        # Validate it's a reasonable age (18-80)
                        age_val = int(age_match.group(1))
                        if 18 <= age_val <= 80:
                            profile.age = age_match.group(1)
                            logger.debug(f"Extracted age (fallback): {profile.age}")
                except Exception as e:
                    logger.debug(f"Age fallback failed: {e}")

            # Fallback: Extract location from anywhere on page
            if not profile.location:
                try:
                    page_text = self.page.inner_text("body")
                    import re
                    # Try multiple location patterns
                    patterns = [
                        r'📍\s*([^,\n]+,\s*[^,\n]+)',  # With pin emoji
                        r'Location[:\s]+([A-Z][a-zA-Z\s]+,\s*[A-Z]{2,})',  # With "Location:" label
                        r'\b([A-Z][a-zA-Z\s]+,\s*(?:USA|UK|CA|AU|NZ|[A-Z]{2}))\b',  # City, Country code
                    ]
                    for pattern in patterns:
                        location_match = re.search(pattern, page_text)
                        if location_match:
                            profile.location = location_match.group(1).strip()
                            logger.debug(f"Extracted location (fallback): {profile.location}")
                            break
                except Exception as e:
                    logger.debug(f"Location fallback failed: {e}")

            # Extract impressive accomplishment
            try:
                # Look for "impressive accomplishment" or similar headings
                accomplishment = None

                # Try to find by label/heading
                labels = self.page.locator("text=/impressive|accomplishment/i").all()
                for label in labels:
                    parent = label.locator("xpath=ancestor::*[2]")
                    text = parent.inner_text(timeout=1000)
                    if len(text) > 20:  # Reasonable length for an accomplishment
                        accomplishment = text.split('\n')[-1].strip()
                        break

                if accomplishment:
                    profile.impressive_accomplishment = accomplishment
            except:
                logger.debug("Could not extract accomplishment")

            # Extract last seen
            try:
                last_seen_elem = self.page.locator("text=/last seen|active/i").first
                if last_seen_elem:
                    profile.last_seen = last_seen_elem.inner_text(timeout=2000).strip()
            except:
                logger.debug("Could not extract last seen")

            # Extract role commitment box - the key info box
            try:
                # Look for the commitment statement
                commitment_patterns = [
                    "text=/I'm technical/i",
                    "text=/actively looking|passively looking|just browsing/i",
                    "text=/committed to an idea|looking for ideas/i"
                ]

                commitment_text = []
                for pattern in commitment_patterns:
                    try:
                        elem = self.page.locator(pattern).first
                        if elem:
                            # Get the parent container which might have full text
                            parent = elem.locator("xpath=ancestor::*[1]")
                            text = parent.inner_text(timeout=1000)
                            if text and text not in commitment_text:
                                commitment_text.append(text.strip())
                    except:
                        continue

                if commitment_text:
                    profile.role_commitment = " ".join(commitment_text)
            except:
                logger.debug("Could not extract role commitment")

            # Extract willing to do roles
            try:
                # Look for "willing to do" section
                roles = []
                role_keywords = ["Product", "Engineering", "Design", "Sales", "Marketing"]

                for keyword in role_keywords:
                    if self.page.locator(f"text=/{keyword}/i").count() > 0:
                        roles.append(keyword)

                if roles:
                    profile.willing_to_do = ", ".join(roles)
            except:
                logger.debug("Could not extract willing to do")

            logger.info(f"Successfully extracted profile: {profile.name}")
            return profile

        except Exception as e:
            logger.error(f"Error extracting profile data: {e}", exc_info=True)
            return None

    def click_skip(self) -> bool:
        """Click the 'Skip for now' button."""
        try:
            # Try multiple possible selectors for skip button
            skip_selectors = [
                "button:has-text('Skip')",
                "button:has-text('skip')",
                "a:has-text('Skip')",
                "[data-test='skip-button']",
                "text=/skip for now/i"
            ]

            for selector in skip_selectors:
                try:
                    button = self.page.locator(selector).first
                    if button.is_visible(timeout=2000):
                        button.click()
                        logger.info("Clicked skip button")
                        return True
                except:
                    continue

            logger.warning("Could not find skip button")
            return False

        except Exception as e:
            logger.error(f"Error clicking skip: {e}")
            return False

    def has_more_profiles(self) -> bool:
        """Check if there are more profiles available."""
        try:
            # Check if we're still on a profile page
            current_url = self.page.url
            if "candidate" in current_url:
                return True

            # Check for "no more matches" or similar messages
            no_more_indicators = [
                "text=/no more|no additional|you've seen all/i",
                "text=/that's everyone/i"
            ]

            for indicator in no_more_indicators:
                if self.page.locator(indicator).count() > 0:
                    logger.info("Detected 'no more profiles' message")
                    return False

            return True

        except:
            return True

    def scrape_profiles(self, max_profiles: Optional[int] = None) -> List[FounderProfile]:
        """Scrape multiple profiles."""
        profiles = []
        max_count = max_profiles or Config.MAX_PROFILES

        logger.info(f"Starting to scrape up to {max_count} profiles")

        for i in range(max_count):
            if not self.has_more_profiles():
                logger.info("No more profiles available")
                break

            profile = self.extract_profile_data()

            if profile:
                profiles.append(profile)
                logger.info(f"Profile {i + 1}/{max_count} extracted: {profile.name}")
            else:
                logger.warning(f"Failed to extract profile {i + 1}")

            # Click skip to go to next profile
            if not self.click_skip():
                logger.warning("Could not skip to next profile, stopping")
                break

            # Random delay
            self._random_delay()

            # Wait for page to load
            try:
                self.page.wait_for_load_state("networkidle", timeout=10000)
            except TimeoutError:
                logger.debug("Timeout waiting for network idle, continuing anyway")

        logger.info(f"Scraping complete. Extracted {len(profiles)} profiles")
        return profiles

    def close(self):
        """Close the browser."""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        logger.info("Browser closed")
