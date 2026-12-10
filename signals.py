"""Typed agent-to-portfolio interface.

Agents can only reduce exposure to the company they researched. The scale is bounded to [0.5, 1.0],
so no agent output can increase a position, and the freed weight becomes cash. Forecast probabilities
are never changed here: events change exposure, not the probability.
"""
from pydantic import BaseModel, Field


class AgentSignal(BaseModel):
    company: str
    scale: float = Field(1.0, ge=0.5, le=1.0)
    reasons: list[str] = Field(default_factory=list)

    @classmethod
    def from_judge(cls, company, judge, severity):
        scale, reasons = 1.0, []
        if severity == "high":
            scale = min(scale, 0.5)
            reasons.append("Red Team severity high: material or conflicting evidence")
        retained = int(judge.get("retained_count", 0))
        if retained == 0:
            scale = min(scale, 0.5)
            reasons.append("No claim survived the Judge")
        elif retained < 2:
            scale = min(scale, 0.75)
            reasons.append("Fewer than two claims survived the Judge")
        return cls(company=company, scale=scale, reasons=reasons)

    def apply(self, company, weights):
        """Scale only the researched company's weight. Scaling down cannot breach a cap."""
        return {c: (w * self.scale if c == company else w) for c, w in weights.items()}
