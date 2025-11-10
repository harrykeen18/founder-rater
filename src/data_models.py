"""Data models for founder profiles and ratings."""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional
import json


@dataclass
class FounderRating:
    """LLM rating breakdown for a founder profile."""
    overall_score: int
    technical_role: int
    startup_experience: int
    accomplishment_quality: int
    ceo_fit: int
    commitment_level: int
    reasoning: str
    key_strengths: List[str] = field(default_factory=list)
    concerns: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "FounderRating":
        """Create rating from dictionary."""
        return cls(
            overall_score=data.get("overall_score", 0),
            technical_role=data.get("technical_role", 0),
            startup_experience=data.get("startup_experience", 0),
            accomplishment_quality=data.get("accomplishment_quality", 0),
            ceo_fit=data.get("ceo_fit", 0),
            commitment_level=data.get("commitment_level", 0),
            reasoning=data.get("reasoning", ""),
            key_strengths=data.get("key_strengths", []),
            concerns=data.get("concerns", [])
        )


@dataclass
class FounderProfile:
    """Complete founder profile with rating."""
    profile_url: str
    name: str
    age: Optional[str] = None
    location: Optional[str] = None
    impressive_accomplishment: Optional[str] = None
    last_seen: Optional[str] = None
    role_commitment: Optional[str] = None
    willing_to_do: Optional[str] = None
    rating: Optional[FounderRating] = None
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_csv_dict(self) -> dict:
        """Convert to flat dictionary for CSV export."""
        base = {
            "profile_url": self.profile_url,
            "name": self.name,
            "age": self.age or "",
            "location": self.location or "",
            "impressive_accomplishment": self.impressive_accomplishment or "",
            "last_seen": self.last_seen or "",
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
