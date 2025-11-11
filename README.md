# YC Founder Matching Bot

Automated scraper and AI-powered rating system for YC Startup School Cofounder Matching profiles.

## Features

- 🤖 **Comprehensive Profile Scraping** - Extracts 20+ data fields with Playwright
- 🧠 **AI-Powered Rating** - Uses local LLM (Qwen3:14b via Ollama) for intelligent matching
- 📊 **Two-Stage Architecture** - Scrape once, rate multiple times with different criteria
- ✨ **Structured Output** - JSON schema validation with Pydantic
- 💾 **Dual Storage** - JSON for raw data, CSV for rated results
- 🎯 **CTO Matching** - Optimized for finding technical co-founders
- 🔄 **Flexible Re-rating** - Re-rate all profiles or specific ones without re-scraping
- 🔒 **Privacy-First** - Local LLM, no external API calls

## Two-Stage Workflow

### Stage 1: Scrape Profiles → JSON
Extract comprehensive profile data without rating (fast, no LLM calls):

```bash
python scrape.py
```

Output: `data/profiles.json` with all profile data

### Stage 2: Rate Profiles → CSV
Rate profiles using LLM and export to sorted CSV:

```bash
# Rate all unrated profiles
python rate.py

# Re-rate specific profiles by URL
python rate.py --ids "https://www.startupschool.org/cofounder-matching/candidate/abc123,..."

# Re-rate ALL profiles (e.g., after tweaking rating criteria)
python rate.py --force
```

Output: `data/rated_founders.csv` sorted by match score

## Quick Start

### 1. Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

**Note on Playwright Browsers:**
- Browsers are installed system-wide to `~/Library/Caches/ms-playwright/` (macOS)
- Total size: ~478 MB (Chromium + headless shell + FFmpeg)
- Shared across all Playwright projects on your system
- To uninstall later: `rm -rf ~/Library/Caches/ms-playwright/`

### 2. Configure Environment

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Edit `.env` and add your Ollama server details:

```
OLLAMA_BASE_URL=http://100.117.234.31:8081
OLLAMA_API_KEY=your_actual_api_key_here
OLLAMA_MODEL=qwen3:14b
```

**Recommended Model:** `qwen3:14b` (14.8B parameters)
- Latest Qwen generation with superior reasoning
- Excellent structured output support
- Performs as well as 32B models
- 9.3GB download size

Alternative models: `llama3.1:8b`, `qwen2.5:7b`, `mistral:7b`

### 3. Run the Two-Stage Pipeline

**Step 1: Scrape profiles**
```bash
python scrape.py
```

The scraper will:
1. Open a browser window
2. Wait for you to manually log in to YC Startup School
3. Extract comprehensive data from each profile
4. Save incrementally to `data/profiles.json`

**Step 2: Rate profiles**
```bash
python rate.py
```

The rating engine will:
1. Load profiles from JSON storage
2. Rate each profile using LLM
3. Export rated profiles to `data/rated_founders.csv`
4. Sort by match score (highest first)

## Comprehensive Data Extraction

The scraper extracts **20+ fields** from each profile:

**Basic Info**
- Name, Age, Location, Last Seen
- Profile Image URL, LinkedIn URL

**About**
- Intro (full bio)
- Free Time (hobbies/interests)

**Background**
- Education (degrees, universities, years)
- Employment History (companies, roles, dates)
- Impressive Accomplishment

**Current Status**
- Role Commitment ("I'm technical, passively looking...")
- Willing to Do (Product, Engineering, Design, etc.)

**Current Startup** (if applicable)
- Startup Name, Description, Progress/Traction
- Already Has Co-founder (Yes/No)
- Why Looking for Another

**What They're Looking For**
- Ideal Co-founder Description
- Technical Preference (technical/non-technical/aligned)
- Idea Commitment (committed/looking/not set)

**Interests**
- Shared Interests (tags)
- Their Interests (tags)

## How Rating Works

The LLM uses **all extracted data** to provide nuanced ratings (0-100 points):

**Scoring Breakdown:**
- **Technical Role (0-25)**: CTO/founding engineer/tech lead experience, engineering leadership
- **Startup Experience (0-20)**: Exits (20), founded (15), early employee (12), worked at startup (8)
- **Accomplishment Quality (0-20)**: PhDs/advanced degrees (15-20), research, FAANG/unicorn experience
- **CEO Fit (0-20)**: Would they complement a product-focused CEO? CTO potential?
- **Commitment Level (0-15)**: Full-time on startup (15), actively looking (12), passive (8), browsing (5)

**Each profile gets:**
- Overall match score (0-100)
- Score breakdown by category
- AI reasoning (2-3 sentences)
- Key strengths (2-4 items)
- Concerns/gaps (if any)

## Output Files

**`data/profiles.json`** - Raw scraped data
- Complete profile information
- All 20+ fields preserved
- JSON format for programmatic access
- Incrementally updated during scraping

**`data/rated_founders.csv`** - Final rated output
- All profile data + ratings
- Sorted by match score (highest first)
- Optimized for spreadsheet viewing
- Only includes rated profiles

## Customization

### Customize Rating Criteria
Edit the prompt in `src/rating_engine.py` → `_build_prompt()` method to adjust:
- Scoring weights and guidelines
- What you're looking for in a co-founder
- Your background and preferences

### Customize Scraping
Edit `src/scraper.py` → `extract_profile_data()` method to:
- Add new fields to extract
- Modify existing selectors
- Adjust wait times or error handling

## Tips & Best Practices

### Scraping
- The bot uses random 2-5 second delays to avoid detection
- Press Ctrl+C to stop anytime - progress saves incrementally to JSON
- Already scraped profiles are updated if you re-scrape the same URL
- Use `caffeinate -i python scrape.py` to prevent laptop sleep during long sessions

### Rating
- Start by rating all profiles: `python rate.py`
- Tweak rating criteria, then re-rate: edit `rating_engine.py` → `python rate.py --force`
- Test rating changes on specific profiles: `python rate.py --ids "url1,url2"`
- JSON storage preserves all data even when re-rating

### Workflow
1. **Scrape first** - Get all the data without LLM overhead
2. **Refine criteria** - Edit rating prompt based on what you see
3. **Rate iteratively** - Use `--force` or `--ids` to test changes
4. **Export final** - `rated_founders.csv` is always up-to-date

## Logs

Detailed logs are saved to `logs/scraper.log` for debugging both scraping and rating.

## Legacy Script

The old monolithic script is backed up as `main_old.py` - it scraped and rated in one pass but didn't support:
- Comprehensive data extraction
- Re-rating without re-scraping
- Selective profile re-rating
- JSON intermediate storage

## Requirements

- Python 3.8+
- Playwright (with Chromium browser installed)
- Access to Ollama server with qwen3:14b model (or compatible alternative)
- Valid YC Startup School account

**Note:** The bot uses Ollama's native structured output feature (requires Ollama v0.5+)
