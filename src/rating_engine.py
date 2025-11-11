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

PROFILE INFORMATION:

Basic Info:
- Name: {profile.name or "Not provided"}
- Age: {profile.age or "Not provided"}
- Location: {profile.location or "Not provided"}
- Last Seen: {profile.last_seen or "Not provided"}

About:
- Intro: {profile.intro or "Not provided"}
- Free Time: {profile.free_time or "Not provided"}

Background:
- Education: {profile.education or "Not provided"}
- Employment History: {profile.employment or "Not provided"}
- Impressive Accomplishment: {profile.impressive_accomplishment or "Not provided"}

Current Status:
- Role Commitment: {profile.role_commitment or "Not provided"}
- Willing to Do: {profile.willing_to_do or "Not provided"}

Current Startup (if applicable):
- Startup Name: {profile.current_startup_name or "None"}
- Description: {profile.current_startup_description or "N/A"}
- Progress/Traction: {profile.current_startup_progress or "N/A"}
- Already Has Co-founder: {"Yes" if profile.has_cofounder else "No"}
- Why Looking for Another: {profile.why_another_cofounder or "N/A"}

What They're Looking For:
- Ideal Co-founder: {profile.ideal_cofounder or "Not specified"}
- Technical Preference: {profile.technical_preference or "Not specified"}
- Idea Commitment: {profile.idea_commitment_preference or "Not specified"}

Interests:
- Shared Interests: {profile.shared_interests or "Not provided"}
- Their Interests: {profile.my_interests or "Not provided"}

SCORING GUIDELINES:

- overall_score (0-100): Total match score combining all factors

- technical_role (0-25): CTO/founding engineer/tech lead experience, engineering leadership
  * Consider employment at top tech companies (FAANG, unicorns, YC companies)
  * Leadership roles and technical depth
  * Past founding experience as technical co-founder

- startup_experience (0-20): Previous startup involvement
  * Exits (20 points) - highest value
  * Founded startup (15 points)
  * Early employee at startup (12 points)
  * Worked at startup (8 points)
  * Look at employment history and current startup info

- accomplishment_quality (0-20): Technical depth, impressiveness, relevance
  * PhD or advanced degrees (15-20 points) - rate these VERY highly
  * Research backgrounds, publications, academic achievements
  * Companies worked at (FAANG, unicorns, etc.)
  * Technical patents, open source contributions, notable projects

- ceo_fit (0-20): Would they complement a product-focused CEO?
  * CTO potential and technical leadership
  * Complementary skills (technical vs product)
  * Communication and collaboration indicators
  * Consider what they're looking for vs what you offer

- commitment_level (0-15): Engagement and seriousness
  * Already full-time on startup (15 points)
  * Actively looking full-time (12 points)
  * Passively looking (8 points)
  * Just browsing (5 points)
  * Profile completeness and detail

PROVIDE:
- reasoning: 2-3 sentence explanation of the overall score, highlighting key factors
- key_strengths: List of 2-4 main strengths (mention PhDs, advanced degrees, notable employers, exits)
- concerns: List of any concerns or gaps (empty list if none - e.g., already committed to another idea, not technical enough, wrong focus area)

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
