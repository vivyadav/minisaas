from fastapi import APIRouter, Depends
from app.models import User
from app.schemas import QuestionRequest, AnswerResponse
from app.dependencies import get_user_from_api_key
from app.services.qa_engine import qa_engine

router = APIRouter(tags=["AI Q&A"])


@router.post("/ask", response_model=AnswerResponse)
def ask_question(
    request: QuestionRequest,
    current_user: User = Depends(get_user_from_api_key),
):
    result = qa_engine.get_answer(request.question)
    return AnswerResponse(**result)
