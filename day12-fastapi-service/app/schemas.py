from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=500,
        examples=["What is the wash capacity of the WF-T1477TP?"],
    )

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("question must have at least 3 characters")
        return v


class Source(BaseModel):
    file: str
    page: int


class AskResponse(BaseModel):
    answer: str
    status: str = Field(description="answered, refused_low_score, refused_by_model or blocked_...")
    top_score: float
    pii_masked: list[str]
    sources: list[Source]
    request_id: str
    latency_ms: int