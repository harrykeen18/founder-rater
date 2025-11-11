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

                # Wait for age and location divs to ensure React has rendered new profile data
                # These are specific to profile pages and indicate DOM is fully updated
                self.page.wait_for_selector('div[title="Age"]', state="attached", timeout=3000)

                # Give React a moment to fully render
                time.sleep(1)

                logger.debug("Profile page fully loaded and rendered")
            except TimeoutError:
                logger.warning("Timeout waiting for profile to load, continuing anyway")

            # Initialize profile with URL
            profile = FounderProfile(profile_url=current_url, name="Unknown")

            # Extract name
            try:
                name = self.page.locator("h1").first.inner_text(timeout=2000)
                if name:
                    profile.name = name.strip()
                    logger.debug(f"Extracted name: {profile.name}")
            except:
                logger.warning("Could not extract name")

            # Extract age - use div with title="Age"
            try:
                age_elem = self.page.locator('div[title="Age"]').first
                age_text = age_elem.inner_text(timeout=2000)
                # Extract just the number (strip any SVG text)
                import re
                age_match = re.search(r'\b(\d{2})\b', age_text)
                if age_match:
                    profile.age = age_match.group(1)
                    logger.debug(f"Extracted age: {profile.age}")
            except Exception as e:
                logger.debug(f"Could not extract age: {e}")

            # Extract location - use div with title="Location"
            try:
                location_elem = self.page.locator('div[title="Location"]').first
                location_text = location_elem.inner_text(timeout=2000)
                # Clean up the text (remove any extra whitespace)
                if location_text:
                    profile.location = location_text.strip()
                    logger.debug(f"Extracted location: {profile.location}")
            except Exception as e:
                logger.debug(f"Could not extract location: {e}")

            # Extract employment history
            try:
                # Find the Employment section and extract all list items
                employment_section = self.page.locator('span:has-text("Employment")').locator('xpath=ancestor::td')
                employment_items = employment_section.locator('li').all()

                if employment_items:
                    employment_list = []
                    for item in employment_items:
                        emp_text = item.inner_text(timeout=1000).strip()
                        if emp_text:
                            employment_list.append(emp_text)

                    if employment_list:
                        # Join with semicolon for better readability in CSV
                        profile.employment = "; ".join(employment_list)
                        logger.debug(f"Extracted employment: {profile.employment}")
            except Exception as e:
                logger.debug(f"Could not extract employment: {e}")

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

        previous_url = None

        for i in range(max_count):
            if not self.has_more_profiles():
                logger.info("No more profiles available")
                break

            # Get current URL before extraction
            current_url = self.page.url

            # Ensure we're on a different profile than before
            if previous_url and current_url == previous_url:
                logger.warning(f"URL hasn't changed from previous iteration: {current_url}")
                # Wait a bit more and check again
                time.sleep(1)
                current_url = self.page.url
                if current_url == previous_url:
                    logger.error("Still on same URL, skipping this iteration")
                    break

            profile = self.extract_profile_data()

            if profile:
                profiles.append(profile)
                logger.info(f"Profile {i + 1}/{max_count} extracted: {profile.name}")
            else:
                logger.warning(f"Failed to extract profile {i + 1}")

            # Store current URL before navigating
            previous_url = self.page.url

            # Click skip to go to next profile
            if not self.click_skip():
                logger.warning("Could not skip to next profile, stopping")
                break

            # Wait for URL to actually change (with timeout)
            url_changed = False
            for attempt in range(10):  # Try for up to 5 seconds
                time.sleep(0.5)
                new_url = self.page.url
                if new_url != previous_url:
                    url_changed = True
                    logger.debug(f"URL changed from {previous_url} to {new_url}")
                    break

            if not url_changed:
                logger.warning("URL did not change after clicking skip")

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
