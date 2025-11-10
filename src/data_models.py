"""Data models for founder profiles and ratings."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
import json
import re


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
    profile_url: str
    name: str
    age: Optional[str] = None
    location: Optional[str] = None
    impressive_accomplishment: Optional[str] = None
    employment: Optional[str] = None
    last_seen: Optional[str] = None
    role_commitment: Optional[str] = None
    willing_to_do: Optional[str] = None
    profile_context: Optional[str] = None  # Full profile content for LLM context (not exported to CSV)
    rating: Optional[FounderRating] = None
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_csv_dict(self) -> dict:
        """Convert to flat dictionary for CSV export."""
        # Extract just the number from "Last seen X days ago"
        last_seen_days = ""
        if self.last_seen:
            # Match number in "Last seen 10 days ago" format
            match = re.search(r'(\d+)\s+days?', self.last_seen)
            if match:
                last_seen_days = match.group(1)
            elif "active now" in self.last_seen.lower():
                last_seen_days = "0"
            else:
                # If format doesn't match expected pattern, keep original
                last_seen_days = self.last_seen

        base = {
            "profile_url": self.profile_url,
            "name": self.name,
            "age": self.age or "",
            "location": self.location or "",
            "impressive_accomplishment": self.impressive_accomplishment or "",
            "employment": self.employment or "",
            "last_seen": last_seen_days,
            "role_commitment": self.role_commitment or "",
            "willing_to_do": self.willing_to_do or "",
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
