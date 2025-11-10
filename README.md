# YC Founder Matching Bot

Automated scraper and AI-powered rating system for YC Startup School Cofounder Matching profiles.

## Features

- 🤖 Automated profile scraping with Playwright
- 🧠 AI-powered rating using local LLM (Qwen3:14b via Ollama)
- 📊 Structured scoring (0-100) with detailed breakdown
- ✨ Native structured output with JSON schema validation
- 💾 Incremental CSV saves (resume-able)
- 🎯 Customized for finding technical co-founders (CTO candidates)
- 🔒 Privacy-first with local LLM (no external API calls)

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

### 3. Run the Bot

```bash
python main.py
```

The bot will:
1. Open a browser window
2. Wait for you to manually log in to YC Startup School
3. Start scraping and rating profiles automatically
4. Save results incrementally to `data/founders.csv`

## How Rating Works

The bot uses a pure LLM approach with structured output (0-100 points):

- **Technical Role (0-25)**: CTO/founding engineer/tech lead experience
- **Startup Experience (0-20)**: Exits, founding experience, early employee
- **Accomplishment Quality (0-20)**: Technical depth and relevance
- **CEO Fit (0-20)**: Would they complement a product-focused CEO?
- **Commitment Level (0-15)**: Actively looking vs just browsing

Each profile gets:
- Overall match score (0-100)
- Score breakdown by category
- AI reasoning explanation
- Key strengths and concerns

## Output

Results are saved to `data/founders.csv` with columns:

- Profile data (name, age, location, accomplishments, etc.)
- Overall score + category breakdowns
- AI reasoning and analysis
- Timestamp

The CSV is automatically sorted by match score (highest first).

## Customization

Edit `src/rating_engine.py` to customize the rating criteria and prompt for your specific needs.

## Logs

Detailed logs are saved to `logs/scraper.log` for debugging.

## Tips

- The bot uses random 2-5 second delays between profiles to avoid detection
- Press Ctrl+C to stop anytime - progress is saved incrementally
- You can resume by running the script again (though it will re-scrape profiles)
- Check the logs if something goes wrong

## Requirements

- Python 3.8+
- Playwright
- Access to Ollama server with qwen3:14b model (or compatible alternative)
- Valid YC Startup School account

**Note:** The bot uses Ollama's native structured output feature (requires Ollama v0.5+)
