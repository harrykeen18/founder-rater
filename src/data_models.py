"""Data models for founder profiles and ratings."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
import json


class FounderRating(BaseModel):
    """LLM rating breakdown for a founder profile (Pydantic model for structured output)."""
    overall_score: int = Field(ge=0, le=100, description="Overall match score 0-100")
    technical_role: int = Field(ge=0, le=25, description="CTO/founding engineer experience score")
    startup_experience: int = Field(ge=0, le=20, description="Exits, founding, early employee score")
    accomplishment_quality: int = Field(ge=0, le=20, description="Technical depth and impact score")
    ceo_fit: int = Field(ge=0, le=20, description="Complement product CEO as CTO score")
    commitment_level: int = Field(ge=0, le=15, description="Active vs passive interest score")
    reasoning: str = Field(description="2-3 sentence explanation of score")
    key_strengths: List[str] = Field(default_factory=list, description="List of strengths")
    concerns: List[str] = Field(default_factory=list, description="List of concerns")


@dataclass
class FounderProfile:
    """Complete founder profile with rating."""
    # Basic Info
    profile_url: str
    name: str
    age: Optional[str] = None
    location: Optional[str] = None
    last_seen: Optional[str] = None
    profile_image_url: Optional[str] = None
    linkedin_url: Optional[str] = None

    # About Me
    intro: Optional[str] = None
    free_time: Optional[str] = None

    # Background
    impressive_accomplishment: Optional[str] = None
    education: Optional[str] = None  # Formatted list of degrees
    employment: Optional[str] = None  # Formatted list of jobs

    # Current Status
    role_commitment: Optional[str] = None  # "I'm technical, passively looking..."
    willing_to_do: Optional[str] = None  # Roles they'll do

    # Current Startup (if applicable)
    current_startup_name: Optional[str] = None
    current_startup_description: Optional[str] = None
    current_startup_progress: Optional[str] = None

    # Co-founder Status
    has_cofounder: Optional[bool] = None
    cofounder_linkedin: Optional[str] = None
    why_another_cofounder: Optional[str] = None

    # What They're Looking For
    ideal_cofounder: Optional[str] = None
    technical_preference: Optional[str] = None  # technical/non-technical/aligned
    idea_commitment_preference: Optional[str] = None  # committed/looking/not set

    # Interests
    shared_interests: Optional[str] = None  # Comma-separated tags
    my_interests: Optional[str] = None  # Comma-separated tags

    # Metadata
    rating: Optional[FounderRating] = None
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_csv_dict(self) -> dict:
        """Convert to flat dictionary for CSV export."""
        base = {
            # Basic Info
            "profile_url": self.profile_url,
            "name": self.name,
            "age": self.age or "",
            "location": self.location or "",
            "last_seen": self.last_seen or "",
            "profile_image_url": self.profile_image_url or "",
            "linkedin_url": self.linkedin_url or "",

            # About Me
            "intro": self.intro or "",
            "free_time": self.free_time or "",

            # Background
            "impressive_accomplishment": self.impressive_accomplishment or "",
            "education": self.education or "",
            "employment": self.employment or "",

            # Current Status
            "role_commitment": self.role_commitment or "",
            "willing_to_do": self.willing_to_do or "",

            # Current Startup
            "current_startup_name": self.current_startup_name or "",
            "current_startup_description": self.current_startup_description or "",
            "current_startup_progress": self.current_startup_progress or "",

            # Co-founder Status
            "has_cofounder": self.has_cofounder if self.has_cofounder is not None else "",
            "cofounder_linkedin": self.cofounder_linkedin or "",
            "why_another_cofounder": self.why_another_cofounder or "",

            # What They're Looking For
            "ideal_cofounder": self.ideal_cofounder or "",
            "technical_preference": self.technical_preference or "",
            "idea_commitment_preference": self.idea_commitment_preference or "",

            # Interests
            "shared_interests": self.shared_interests or "",
            "my_interests": self.my_interests or "",

            # Metadata
            "scraped_at": self.scraped_at
        }

        if self.rating:
            base.update({
                "overall_score": self.rating.overall_score,
                "technical_role_score": self.rating.technical_role,
                "startup_experience_score": self.rating.startup_experience,
                "accomplishment_score": self.rating.accomplishment_quality,
                "ceo_fit_score": self.rating.ceo_fit,
                "commitment_score": self.rating.commitment_level,
                "reasoning": self.rating.reasoning,
                "key_strengths": json.dumps(self.rating.key_strengths),
                "concerns": json.dumps(self.rating.concerns)
            })
        else:
            base.update({
                "overall_score": None,
                "technical_role_score": None,
                "startup_experience_score": None,
                "accomplishment_score": None,
                "ceo_fit_score": None,
                "commitment_score": None,
                "reasoning": "",
                "key_strengths": "[]",
                "concerns": "[]"
            })

        return base
