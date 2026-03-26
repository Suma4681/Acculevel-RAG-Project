from pydantic import BaseModel, Field


class QuestionResponse(BaseModel):
    question: str = Field(..., description="Original user question")
    answer: str = Field(..., description="Grounded answer generated from retrieved records")
    inspection_ids: list[str] = Field(default_factory=list, description="Inspection IDs supporting the answer")