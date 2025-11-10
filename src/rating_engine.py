"""Rating engine using Ollama LLM with native structured output for founder profile evaluation."""
import logging
import ollama
from typing import Optional
from src.config import Config
from src.data_models import FounderProfile, FounderRating

logger = logging.getLogger(__name__)


class RatingEngine:
    """Engine for rating founder profiles using LLM with structured output."""

    def __init__(self):
        self.model = Config.OLLAMA_MODEL
        self.base_url = Config.OLLAMA_BASE_URL
        # Initialize ollama client with custom host if needed
        if self.base_url != "http://localhost:11434":
            self.client = ollama.Client(host=self.base_url)
        else:
            self.client = ollama.Client()

    def _build_prompt(self, profile: FounderProfile) -> str:
        """Build the LLM prompt for rating a profile."""
        prompt = f"""Rate this YC cofounder candidate for someone who previously exited a startup in the AI space as CEO and is looking for a technical CTO co-founder.

Profile Information:
- Name: {profile.name or "Not provided"}
- Location: {profile.location or "Not provided"}
- Employment History: {profile.employment or "Not provided"}
- Impressive Accomplishment: {profile.impressive_accomplishment or "Not provided"}
- Commitment Statement: {profile.role_commitment or "Not provided"}
- Willing to do roles: {profile.willing_to_do or "Not provided"}
- Last Seen: {profile.last_seen or "Not provided"}

Additional Profile Context (Full Profile Information):
{profile.profile_context or "Not provided"}

Scoring Guidelines:
- overall_score (0-100): Total match score combining all factors
- technical_role (0-25): CTO/founding engineer/tech lead experience, engineering leadership. Consider employment at top tech companies and startups.
- startup_experience (0-20): Exits (20), founded (15), early employee (12), startup experience (8). Look at employment history for startup names.
- accomplishment_quality (0-20): Technical depth, impressiveness, relevance to startups. Rate PhDs and advanced degrees highly (15-20 points). Value research backgrounds, publications, and academic achievements. Consider companies worked at (e.g., FAANG, unicorns, YC companies).
- ceo_fit (0-20): Would they complement a product-focused CEO? CTO potential?
- commitment_level (0-15): Actively looking (15), passively looking (10), just browsing (5), profile quality

Provide:
- reasoning: 2-3 sentence explanation of the overall score
- key_strengths: List of 2-4 main strengths (include "PhD" or "Advanced degree" if applicable, mention notable employers)
- concerns: List of any concerns or gaps (empty list if none)

Return the rating as structured JSON matching the schema."""

        return prompt

    def rate_profile(self, profile: FounderProfile) -> Optional[FounderRating]:
        """Rate a founder profile using the LLM with structured output."""
        logger.info(f"Rating profile: {profile.name}")

        try:
            prompt = self._build_prompt(profile)

            # Use ollama's structured output with Pydantic schema
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                format=FounderRating.model_json_schema(),
                options={
                    'temperature': 0,  # Deterministic output
                }
            )

            # Parse and validate response with Pydantic
            rating = FounderRating.model_validate_json(
                response['message']['content']
            )

            logger.info(f"Rated {profile.name}: {rating.overall_score}/100")
            return rating

        except ollama.ResponseError as e:
            logger.error(f"Ollama API error for {profile.name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error rating profile {profile.name}: {e}", exc_info=True)
            return None
