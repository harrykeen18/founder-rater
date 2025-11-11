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
        """Extract comprehensive profile data from the current page."""
        try:
            # Get current URL
            current_url = self.page.url
            logger.info(f"Extracting data from: {current_url}")

            # Wait for React content to load - wait for key elements
            try:
                self.page.wait_for_selector("h1", state="visible", timeout=5000)
                self.page.wait_for_selector('div[title="Age"]', state="attached", timeout=3000)
                time.sleep(1)  # Give React a moment to fully render
                logger.debug("Profile page fully loaded and rendered")
            except TimeoutError:
                logger.warning("Timeout waiting for profile to load, continuing anyway")

            # Initialize profile with URL
            profile = FounderProfile(profile_url=current_url, name="Unknown")

            # === BASIC INFO ===

            # Extract name
            try:
                name = self.page.locator("h1").first.inner_text(timeout=2000)
                if name:
                    profile.name = name.strip()
                    logger.debug(f"Extracted name: {profile.name}")
            except:
                logger.warning("Could not extract name")

            # Extract profile image
            try:
                img = self.page.locator('img[alt="candidate avatar"]').first
                if img:
                    profile.profile_image_url = img.get_attribute("src")
                    logger.debug(f"Extracted profile image")
            except Exception as e:
                logger.debug(f"Could not extract profile image: {e}")

            # Extract age
            try:
                age_elem = self.page.locator('div[title="Age"]').first
                age_text = age_elem.inner_text(timeout=2000)
                import re
                age_match = re.search(r'\b(\d{2})\b', age_text)
                if age_match:
                    profile.age = age_match.group(1)
                    logger.debug(f"Extracted age: {profile.age}")
            except Exception as e:
                logger.debug(f"Could not extract age: {e}")

            # Extract location
            try:
                location_elem = self.page.locator('div[title="Location"]').first
                location_text = location_elem.inner_text(timeout=2000)
                if location_text:
                    profile.location = location_text.strip()
                    logger.debug(f"Extracted location: {profile.location}")
            except Exception as e:
                logger.debug(f"Could not extract location: {e}")

            # Extract last seen
            try:
                last_seen_elem = self.page.locator('div[title="Last seen on co-founder matching"]').first
                if last_seen_elem:
                    profile.last_seen = last_seen_elem.inner_text(timeout=2000).strip()
                    logger.debug(f"Extracted last seen: {profile.last_seen}")
            except Exception as e:
                logger.debug(f"Could not extract last seen: {e}")

            # Extract LinkedIn URL
            try:
                linkedin_elem = self.page.locator('div[title*="linkedin.com"]').first
                if linkedin_elem:
                    profile.linkedin_url = linkedin_elem.get_attribute("title")
                    logger.debug(f"Extracted LinkedIn URL")
            except Exception as e:
                logger.debug(f"Could not extract LinkedIn URL: {e}")

            # === ABOUT ME SECTION ===

            # Extract Intro
            try:
                intro_section = self.page.locator('span:has-text("Intro")').locator('xpath=following-sibling::div').first
                if intro_section:
                    profile.intro = intro_section.inner_text(timeout=2000).strip()
                    logger.debug(f"Extracted intro")
            except Exception as e:
                logger.debug(f"Could not extract intro: {e}")

            # Extract Free Time
            try:
                free_time_section = self.page.locator('span:has-text("Free Time")').locator('xpath=following-sibling::div').first
                if free_time_section:
                    profile.free_time = free_time_section.inner_text(timeout=2000).strip()
                    logger.debug(f"Extracted free time")
            except Exception as e:
                logger.debug(f"Could not extract free time: {e}")

            # === BACKGROUND SECTION ===

            # Extract impressive accomplishment
            try:
                accomplishment_section = self.page.locator('span:has-text("Impressive accomplishment")').locator('xpath=following-sibling::div').first
                if accomplishment_section:
                    profile.impressive_accomplishment = accomplishment_section.inner_text(timeout=2000).strip()
                    logger.debug(f"Extracted accomplishment")
            except Exception as e:
                logger.debug(f"Could not extract accomplishment: {e}")

            # Extract education
            try:
                education_section = self.page.locator('span:has-text("Education")').locator('xpath=following-sibling::div').first
                if education_section:
                    education_items = education_section.locator('li').all()
                    if education_items:
                        education_list = [item.inner_text(timeout=1000).strip() for item in education_items]
                        profile.education = "; ".join(education_list)
                        logger.debug(f"Extracted education")
            except Exception as e:
                logger.debug(f"Could not extract education: {e}")

            # Extract employment
            try:
                employment_section = self.page.locator('span:has-text("Employment")').locator('xpath=following-sibling::div').first
                if employment_section:
                    employment_items = employment_section.locator('li').all()
                    if employment_items:
                        employment_list = [item.inner_text(timeout=1000).strip() for item in employment_items]
                        profile.employment = "; ".join(employment_list)
                        logger.debug(f"Extracted employment")
            except Exception as e:
                logger.debug(f"Could not extract employment: {e}")

            # === CURRENT STATUS ===

            # Extract role commitment
            try:
                # Look for the commitment box with "I'm technical..." text
                commitment_elem = self.page.locator('p.css-vqx3x2').first
                if commitment_elem:
                    profile.role_commitment = commitment_elem.inner_text(timeout=2000).strip()
                    logger.debug(f"Extracted role commitment")
            except Exception as e:
                logger.debug(f"Could not extract role commitment: {e}")

            # Extract willing to do
            try:
                # Look for "I'm willing to do" text
                willing_elem = self.page.locator('text=/willing to do/i').locator('xpath=ancestor::p').first
                if willing_elem:
                    text = willing_elem.inner_text(timeout=2000)
                    # Extract the roles mentioned
                    roles = []
                    for role in ["Product", "Engineering", "Design", "Sales", "Marketing"]:
                        if role in text:
                            roles.append(role)
                    if roles:
                        profile.willing_to_do = ", ".join(roles)
                        logger.debug(f"Extracted willing to do")
            except Exception as e:
                logger.debug(f"Could not extract willing to do: {e}")

            # === CURRENT STARTUP ===

            try:
                # Look for startup name (bold text before "About my current co-founder" or other sections)
                startup_name_elem = self.page.locator('div.css-bcaew0 b').first
                if startup_name_elem:
                    startup_name = startup_name_elem.inner_text(timeout=1000).strip()
                    # Make sure it's not a section header
                    if startup_name and not any(x in startup_name for x in ["About", "Background", "What I'm"]):
                        profile.current_startup_name = startup_name
                        logger.debug(f"Extracted startup name: {startup_name}")

                        # Extract startup description
                        startup_desc_section = self.page.locator(f'span:has-text("{startup_name}")').locator('xpath=following-sibling::div').first
                        if startup_desc_section:
                            profile.current_startup_description = startup_desc_section.inner_text(timeout=2000).strip()
                            logger.debug(f"Extracted startup description")

                        # Extract startup progress
                        progress_section = self.page.locator('span:has-text("Progress")').locator('xpath=following-sibling::div').first
                        if progress_section:
                            profile.current_startup_progress = progress_section.inner_text(timeout=2000).strip()
                            logger.debug(f"Extracted startup progress")
            except Exception as e:
                logger.debug(f"Could not extract startup info: {e}")

            # === CO-FOUNDER STATUS ===

            try:
                # Check if they already have a co-founder
                has_cofounder_text = self.page.locator('text=/already have a.*co-founder/i').first
                if has_cofounder_text:
                    profile.has_cofounder = True

                    # Extract co-founder LinkedIn
                    cofounder_linkedin = self.page.locator('a:has-text("Here\'s their LinkedIn")').first
                    if cofounder_linkedin:
                        profile.cofounder_linkedin = cofounder_linkedin.get_attribute("href")

                    # Extract why looking for another
                    why_section = self.page.locator('span:has-text("Why I\'m looking for another co-founder")').locator('xpath=following-sibling::div').first
                    if why_section:
                        profile.why_another_cofounder = why_section.inner_text(timeout=2000).strip()
                        logger.debug(f"Extracted co-founder info")
            except Exception as e:
                logger.debug(f"Could not extract co-founder status: {e}")

            # === WHAT THEY'RE LOOKING FOR ===

            try:
                # Extract ideal co-founder description
                ideal_section = self.page.locator('span:has-text("Ideal co-founder")').locator('xpath=following-sibling::div').first
                if ideal_section:
                    profile.ideal_cofounder = ideal_section.inner_text(timeout=2000).strip()
                    logger.debug(f"Extracted ideal co-founder")

                # Extract technical preference
                tech_pref_elem = self.page.locator('text=/technical.*non-technical/i').first
                if tech_pref_elem:
                    text = tech_pref_elem.inner_text(timeout=1000)
                    if "non-technical" in text.lower():
                        profile.technical_preference = "non-technical"
                    elif "technical" in text.lower():
                        profile.technical_preference = "technical"
                    logger.debug(f"Extracted technical preference")

                # Extract idea commitment preference
                idea_pref_elem = self.page.locator('text=/not set.*specific idea|committed.*idea|looking for ideas/i').first
                if idea_pref_elem:
                    text = idea_pref_elem.inner_text(timeout=1000)
                    if "not set" in text.lower():
                        profile.idea_commitment_preference = "not set on specific idea"
                    elif "committed" in text.lower():
                        profile.idea_commitment_preference = "committed to an idea"
                    elif "looking for" in text.lower():
                        profile.idea_commitment_preference = "looking for ideas"
                    logger.debug(f"Extracted idea preference")
            except Exception as e:
                logger.debug(f"Could not extract what they're looking for: {e}")

            # === INTERESTS ===

            try:
                # Extract shared interests
                shared_section = self.page.locator('span:has-text("Our shared interests")').locator('xpath=following-sibling::div').first
                if shared_section:
                    interest_tags = shared_section.locator('div.css-1iujaz8').all()
                    if interest_tags:
                        interests = [tag.inner_text(timeout=500).strip() for tag in interest_tags]
                        profile.shared_interests = ", ".join(interests)
                        logger.debug(f"Extracted shared interests")

                # Extract my interests
                my_section = self.page.locator('span:has-text("My interests")').locator('xpath=following-sibling::div').first
                if my_section:
                    interest_tags = my_section.locator('div.css-17813s4').all()
                    if interest_tags:
                        interests = [tag.inner_text(timeout=500).strip() for tag in interest_tags]
                        profile.my_interests = ", ".join(interests)
                        logger.debug(f"Extracted my interests")
            except Exception as e:
                logger.debug(f"Could not extract interests: {e}")

            logger.info(f"Successfully extracted comprehensive profile: {profile.name}")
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
