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
        """Extract comprehensive profile data using optimized batch extraction."""
        try:
            # Get current URL
            current_url = self.page.url
            logger.info(f"Extracting data from: {current_url}")

            # Optimized wait - ensure React has rendered (Phase 1 optimization)
            try:
                self.page.wait_for_load_state("domcontentloaded", timeout=3000)
                self.page.wait_for_selector("h1", state="visible", timeout=2000)
                logger.debug("Profile page loaded and ready")
            except TimeoutError:
                logger.warning("Timeout waiting for profile to load")
                return None

            # BATCH EXTRACTION - All fields in ONE JavaScript execution (Phase 2 optimization)
            data = self.page.evaluate("""
                () => {
                    // Helper functions for DOM queries
                    const get = (sel) => {
                        const elem = document.querySelector(sel);
                        return elem?.innerText?.trim() || null;
                    };

                    const getAttr = (sel, attr) => {
                        const elem = document.querySelector(sel);
                        return elem?.getAttribute(attr) || null;
                    };

                    const getAll = (sel) => {
                        const elements = document.querySelectorAll(sel);
                        return Array.from(elements).map(e => e.innerText.trim()).filter(Boolean);
                    };

                    const getByTitle = (title) => get(`div[title="${title}"]`);

                    const getFollowing = (spanText) => {
                        const spans = Array.from(document.querySelectorAll('span'));
                        const span = spans.find(s => s.innerText.includes(spanText));
                        if (!span) return null;
                        const nextDiv = span.parentElement?.querySelector('div') ||
                                      span.nextElementSibling;
                        return nextDiv?.innerText?.trim() || null;
                    };

                    const getListAfterSpan = (spanText) => {
                        const spans = Array.from(document.querySelectorAll('span'));
                        const span = spans.find(s => s.innerText.trim() === spanText);
                        if (!span) return [];
                        const items = span.parentElement?.querySelectorAll('li') || [];
                        return Array.from(items).map(li => li.innerText.trim()).filter(Boolean);
                    };

                    // Extract age with regex
                    const ageText = getByTitle('Age');
                    const ageMatch = ageText?.match(/\\b(\\d{2})\\b/);

                    // Extract willing to do roles - find paragraph containing "willing to do"
                    const paragraphs = Array.from(document.querySelectorAll('p'));
                    const willingPara = paragraphs.find(p => p.innerText.includes('willing to do'));
                    const willingText = willingPara?.innerText || '';
                    const roles = ['Product', 'Engineering', 'Design', 'Sales', 'Marketing']
                        .filter(role => willingText.includes(role));

                    // Extract technical preference - search all paragraphs
                    const allParagraphText = paragraphs.map(p => p.innerText).join(' ');
                    let technicalPreference = null;
                    if (allParagraphText.toLowerCase().includes('non-technical')) {
                        technicalPreference = 'non-technical';
                    } else if (allParagraphText.toLowerCase().includes('technical')) {
                        technicalPreference = 'technical';
                    }

                    // Extract idea commitment preference
                    let ideaCommitment = null;
                    if (allParagraphText.toLowerCase().includes('not set')) {
                        ideaCommitment = 'not set on specific idea';
                    } else if (allParagraphText.toLowerCase().includes('committed to an idea')) {
                        ideaCommitment = 'committed to an idea';
                    } else if (allParagraphText.toLowerCase().includes('looking for ideas')) {
                        ideaCommitment = 'looking for ideas';
                    }

                    // Extract startup name (avoid section headers)
                    const startupNameElem = document.querySelector('div.css-bcaew0 b');
                    const startupName = startupNameElem?.innerText?.trim();
                    const isValidStartupName = startupName &&
                        !startupName.includes('About') &&
                        !startupName.includes('Background') &&
                        !startupName.includes("What I'm");

                    // Return all extracted data
                    return {
                        // Basic Info
                        name: get('h1'),
                        age: ageMatch ? ageMatch[1] : null,
                        location: getByTitle('Location'),
                        last_seen: getByTitle('Last seen on co-founder matching'),
                        profile_image_url: getAttr('img[alt="candidate avatar"]', 'src'),
                        linkedin_url: document.querySelector('div[title*="linkedin.com"]')?.getAttribute('title'),

                        // About Me
                        intro: getFollowing('Intro'),
                        free_time: getFollowing('Free Time'),

                        // Background
                        impressive_accomplishment: getFollowing('Impressive accomplishment'),
                        education: getListAfterSpan('Education'),
                        employment: getListAfterSpan('Employment'),

                        // Current Status
                        role_commitment: get('p.css-vqx3x2'),
                        willing_to_do: roles,

                        // Current Startup
                        startup_name: isValidStartupName ? startupName : null,
                        startup_description: isValidStartupName ? getFollowing(startupName) : null,
                        startup_progress: getFollowing('Progress'),

                        // What They're Looking For
                        ideal_cofounder: getFollowing('Ideal co-founder'),
                        technical_preference: technicalPreference,
                        idea_commitment_preference: ideaCommitment,

                        // Interests
                        shared_interests: getAll('div.css-1iujaz8'),
                        my_interests: getAll('div.css-17813s4')
                    };
                }
            """)

            # Build profile from extracted data
            profile = FounderProfile(
                profile_url=current_url,
                name=data.get('name') or 'Unknown',
                age=data.get('age'),
                location=data.get('location'),
                last_seen=data.get('last_seen'),
                profile_image_url=data.get('profile_image_url'),
                linkedin_url=data.get('linkedin_url'),

                intro=data.get('intro'),
                free_time=data.get('free_time'),

                impressive_accomplishment=data.get('impressive_accomplishment'),
                education='; '.join(data.get('education', [])) if data.get('education') else None,
                employment='; '.join(data.get('employment', [])) if data.get('employment') else None,

                role_commitment=data.get('role_commitment'),
                willing_to_do=', '.join(data.get('willing_to_do', [])) if data.get('willing_to_do') else None,

                current_startup_name=data.get('startup_name'),
                current_startup_description=data.get('startup_description'),
                current_startup_progress=data.get('startup_progress'),

                ideal_cofounder=data.get('ideal_cofounder'),
                technical_preference=data.get('technical_preference'),
                idea_commitment_preference=data.get('idea_commitment_preference'),

                shared_interests=', '.join(data.get('shared_interests', [])) if data.get('shared_interests') else None,
                my_interests=', '.join(data.get('my_interests', [])) if data.get('my_interests') else None
            )

            logger.info(f"Successfully extracted profile: {profile.name} (optimized batch extraction)")
            return profile

        except Exception as e:
            logger.error(f"Error extracting profile data: {e}", exc_info=True)
            return None

    def click_skip(self) -> bool:
        """Click the 'Skip for now' button and wait for navigation."""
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
                        # Set up navigation listener BEFORE clicking to prevent race condition
                        with self.page.expect_navigation(timeout=15000):
                            button.click()
                        logger.info("Clicked skip button and navigation completed")
                        return True
                except TimeoutError:
                    logger.warning(f"Navigation timeout after clicking skip with selector: {selector}")
                    # Try next selector
                    continue
                except Exception as e:
                    logger.debug(f"Failed with selector {selector}: {e}")
                    continue

            logger.warning("Could not find skip button or navigate")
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

            # Extract current profile
            profile = self.extract_profile_data()

            if profile:
                profiles.append(profile)
                logger.info(f"Profile {i + 1}/{max_count} extracted: {profile.name}")
            else:
                logger.warning(f"Failed to extract profile {i + 1}")

            # Click skip to go to next profile (now handles navigation internally)
            if not self.click_skip():
                # Check if we're at the end or if there was an error
                if not self.has_more_profiles():
                    logger.info("No more profiles available")
                else:
                    logger.warning("Could not skip to next profile")
                break

            # Wait for new page to be fully rendered (React hydration)
            try:
                self.page.wait_for_selector("h1", state="visible", timeout=5000)
                logger.debug("New profile page loaded")
            except TimeoutError:
                logger.warning("Timeout waiting for new profile to load, continuing anyway")

            # Random delay
            self._random_delay()

        logger.info(f"Scraping complete. Extracted {len(profiles)} profiles")
        return profiles

    def close(self):
        """Close the browser."""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        logger.info("Browser closed")
