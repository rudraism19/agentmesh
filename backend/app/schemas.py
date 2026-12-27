from pydantic import BaseModel, Field

class TaskCreate(BaseModel):
    title: str = "Synthetic cybersecurity incident response"
    description: str = "Analyze synthetic login telemetry, investigate indicators, and validate recommendations."
    required_capabilities: list[str] = Field(default_factory=lambda: ["log_analysis", "threat_research", "validation"])

class ReviewCreate(BaseModel):
    task_id: str
    reviewer_id: str
    target_id: str
    rating: int = Field(ge=1, le=5)
