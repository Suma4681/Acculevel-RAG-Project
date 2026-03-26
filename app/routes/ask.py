from fastapi import APIRouter, HTTPException

from app.schemas.request_schema import QuestionRequest
from app.schemas.response_schema import QuestionResponse
from app.services.rag_service import answer_question


router = APIRouter(prefix="/ask", tags=["Ask"])


@router.post("/", response_model=QuestionResponse)
def ask_question(payload: QuestionRequest) -> QuestionResponse:
    question = payload.question.strip()

    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        result = answer_question(question)

        return QuestionResponse(
            question=result["question"],
            answer=result["answer"],
            inspection_ids=result["inspection_ids"],
        )
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"RAG pipeline failed: {error}")