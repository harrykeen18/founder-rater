"""Rating engine using Ollama LLM for founder profile evaluation."""
import requests
import json
import logging
import re
from typing import Optional
from src.config import Config
from src.data_models import FounderProfile, FounderRating

logger = logging.getLogger(__name__)


def extract_json_from_text(text: str) -> Optional[dict]:
    """Extract JSON object from text that may contain other content."""
    # Try to parse directly first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object in the text
    # Look for content between curly braces
    json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except json.JSONDecodeError:
            pass

    # Try to find the last occurrence of {
    start = text.rfind('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and start < end:
        try:
            return json.loads(text[start:end+1])
        except json.JSONDecodeError:
            pass

    return None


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
        prompt = f"""Rate this YC cofounder candidate for someone who previously exited a synthetic data startup as CEO and is looking for a technical CTO co-founder.

Profile:
- Name: {profile.name or "Not provided"}
- Location: {profile.location or "Not provided"}
- Accomplishment: {profile.impressive_accomplishment or "Not provided"}
- Commitment: {profile.role_commitment or "Not provided"}
- Willing to do: {profile.willing_to_do or "Not provided"}

Output ONLY this JSON (no other text):
{{
  "overall_score": 75,
  "technical_role": 20,
  "startup_experience": 15,
  "accomplishment_quality": 18,
  "ceo_fit": 15,
  "commitment_level": 12,
  "reasoning": "Strong technical background with startup experience. Good CTO potential.",
  "key_strengths": ["Technical depth", "Startup experience"],
  "concerns": ["Only passively looking"]
}}

Scoring:
- technical_role (0-25): CTO/founding engineer experience
- startup_experience (0-20): Exits=20, founded=15, early employee=12
- accomplishment_quality (0-20): Technical depth and impact
- ceo_fit (0-20): Complement product CEO as technical CTO?
- commitment_level (0-15): Active=15, passive=10, browsing=5

JSON only:"""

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
            # Try to extract JSON from response (handles mixed text + JSON)
            rating_data = extract_json_from_text(response)

            if not rating_data:
                logger.error(f"Could not extract JSON from response for {profile.name}")
                logger.error(f"Raw response: {response[:500]}")
                return None

            rating = FounderRating.from_dict(rating_data)
            logger.info(f"Rated {profile.name}: {rating.overall_score}/100")
            return rating

        except Exception as e:
            logger.error(f"Error parsing rating for {profile.name}: {e}")
            logger.error(f"Raw response: {response[:500]}")
            return None
