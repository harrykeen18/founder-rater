"""Rating engine using Ollama LLM for founder profile evaluation."""
import requests
import json
import logging
from typing import Optional
from src.config import Config
from src.data_models import FounderProfile, FounderRating

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for interacting with Ollama API."""

    def __init__(self):
        self.base_url = Config.OLLAMA_BASE_URL
        self.api_key = Config.OLLAMA_API_KEY
        self.model = Config.OLLAMA_MODEL
        self.headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            self.headers["Authorization"] = f"Bearer {self.api_key}"

    def generate(self, prompt: str, max_retries: int = 2) -> Optional[str]:
        """Generate completion from Ollama API."""
        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }

        for attempt in range(max_retries):
            try:
                response = requests.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=60
                )
                response.raise_for_status()

                result = response.json()
                return result.get("response", "")

            except requests.exceptions.RequestException as e:
                logger.error(f"Ollama API error (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt == max_retries - 1:
                    return None

        return None


class RatingEngine:
    """Engine for rating founder profiles using LLM."""

    def __init__(self):
        self.client = OllamaClient()

    def _build_prompt(self, profile: FounderProfile) -> str:
        """Build the LLM prompt for rating a profile."""
        prompt = f"""You are evaluating potential CTO co-founders for someone who:
- Previously founded & exited a synthetic data company as CEO
- Product-oriented with strong technical background
- Seeking a technical co-founder to be CTO
- Values: startup experience (especially exits), technical depth, engineering leadership

Analyze this YC cofounder matching profile and return ONLY valid JSON with this exact structure:

{{
  "overall_score": 0-100,
  "technical_role": 0-25,
  "startup_experience": 0-20,
  "accomplishment_quality": 0-20,
  "ceo_fit": 0-20,
  "commitment_level": 0-15,
  "reasoning": "2-3 sentence explanation of score",
  "key_strengths": ["strength 1", "strength 2"],
  "concerns": ["concern 1"] or []
}}

Scoring Guidelines:
- technical_role (0-25): CTO/founding engineer/tech lead experience, engineering leadership
- startup_experience (0-20): Exits (20), founded (15), early employee (12), startup experience (8)
- accomplishment_quality (0-20): Impressiveness, technical depth, relevance to startups
- ceo_fit (0-20): Would they complement a product-focused CEO? CTO potential?
- commitment_level (0-15): Actively looking (15), passively (10), just browsing (5), profile quality

Profile Data:
- Name: {profile.name or "Not provided"}
- Age: {profile.age or "Not provided"}
- Location: {profile.location or "Not provided"}
- Impressive Accomplishment: {profile.impressive_accomplishment or "Not provided"}
- Commitment: {profile.role_commitment or "Not provided"}
- Willing to do: {profile.willing_to_do or "Not provided"}
- Last Seen: {profile.last_seen or "Not provided"}

Return ONLY the JSON object, no other text."""

        return prompt

    def rate_profile(self, profile: FounderProfile) -> Optional[FounderRating]:
        """Rate a founder profile using the LLM."""
        logger.info(f"Rating profile: {profile.name}")

        prompt = self._build_prompt(profile)
        response = self.client.generate(prompt)

        if not response:
            logger.error(f"No response from Ollama for {profile.name}")
            return None

        try:
            # Parse JSON response
            rating_data = json.loads(response)
            rating = FounderRating.from_dict(rating_data)
            logger.info(f"Rated {profile.name}: {rating.overall_score}/100")
            return rating

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON response for {profile.name}: {e}")
            logger.error(f"Raw response: {response[:500]}")
            return None
        except Exception as e:
            logger.error(f"Error parsing rating for {profile.name}: {e}")
            return None
