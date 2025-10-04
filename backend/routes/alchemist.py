from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.alchemist import AlchemistService

router = APIRouter()
alchemist_service = AlchemistService()

class GenerationRequest(BaseModel):
    command_type: str
    user_prompt: str
    context: str = ""

@router.post("/generate")
async def generate_latex(request: GenerationRequest):
    try:
        result = alchemist_service.generate_latex(
            command_type=request.command_type,
            user_prompt=request.user_prompt,
            context=request.context
        )
        
        return {
            "success": True,
            "latex_code": result,
            "command_type": request.command_type
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")