"""Main FastAPI application for HealthGuide"""
from fastapi import FastAPI, HTTPException, Depends  # pyright: ignore[reportMissingImports]
from fastapi.middleware.cors import CORSMiddleware  # pyright: ignore[reportMissingImports]
from sqlalchemy.orm import Session  # pyright: ignore[reportMissingImports]
from typing import List
import uuid
from datetime import datetime
from pydantic import BaseModel
import requests

from app.config import settings
from app.models import (
    ConversationRequest, ConversationResponse, TriageResult, TriageLevel,
    ProviderRequest, Provider, SummaryResponse, Message
)
from app.database import get_db, init_db, save_conversation, get_conversation, save_temperature, get_temperature_history
from app.llm_service import get_llm_service
from app.red_flags import check_red_flags, get_red_flag_response
from app.providers import get_providers
from app.fever_diseases import identify_fever_type, get_disease_recommendations


def normalize_message_dict(msg_dict: dict) -> dict:
    """Normalize a message dictionary to ensure all values are JSON serializable"""
    normalized = {}
    for key, value in msg_dict.items():
        if isinstance(value, datetime):
            normalized[key] = value.isoformat()
        else:
            normalized[key] = value
    return normalized


# Initialize FastAPI app
app = FastAPI(
    title="HealthGuide - Fever Helpline API",
    description="AI-powered fever triage and guidance system",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()


# Health check endpoint
@app.get("/")
async def root():
    return {"message": "HealthGuide API is running", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "HealthGuide API"}


# ------------------- TRIAGE ENDPOINT ------------------- #
@app.post("/api/triage", response_model=ConversationResponse)
async def triage(
    request: ConversationRequest,
    db: Session = Depends(get_db)
):
    """
    Main triage endpoint that processes user messages and provides guidance.
    """
    try:
        provider = request.llm_provider or settings.llm_provider
        llm_service = get_llm_service(provider=provider)
        enhanced_message = request.message

        if request.symptom_data:
            symptom_data = request.symptom_data
            if symptom_data.emergency_detected:
                enhanced_message = f"EMERGENCY SYMPTOMS DETECTED: {request.message}"
            if symptom_data.symptoms:
                symptom_list = ", ".join(symptom_data.symptoms)
                enhanced_message = f"{request.message}\n\nSelected symptoms: {symptom_list}"

                # ----------------- RED FLAG DETECTION (Frontend-driven) -----------------
        emergency_flag = request.symptom_data.emergency_detected if request.symptom_data else False

        # Only perform red flag check if the frontend marked an emergency
        red_flag = check_red_flags(request.message, emergency_flag) or check_red_flags(enhanced_message, emergency_flag)

        # Fallback safety: if emergency flag true but no keyword matched, still mark as emergency
        if emergency_flag and not red_flag:
            red_flag = "Emergency symptoms selected via symptom selector"


        if red_flag:
            conversation_dicts = []
            for msg in request.conversation_history:
                if isinstance(msg, dict):
                    conversation_dicts.append(normalize_message_dict(msg))
                elif isinstance(msg, Message):
                    ts = getattr(msg, "timestamp", datetime.now()).isoformat()
                    conversation_dicts.append({
                        "role": msg.role, "content": msg.content, "timestamp": ts
                    })
            messages = conversation_dicts + [
                {"role": "user", "content": request.message, "timestamp": datetime.now().isoformat()},
                {"role": "assistant", "content": get_red_flag_response(red_flag), "timestamp": datetime.now().isoformat()}
            ]
            save_conversation(
                db=db,
                session_id=request.session_id,
                messages=messages,
                triage_level=TriageLevel.EMERGENCY.value,
                red_flag=red_flag
            )
            return ConversationResponse(
                session_id=request.session_id,
                message=get_red_flag_response(red_flag),
                triage_result=TriageResult(
                    triage_level=TriageLevel.EMERGENCY,
                    escalate=True,
                    summary=f"Red flag symptom detected: {red_flag}",
                    recommended_next_steps=[
                        "Call emergency services immediately",
                        "Go to the nearest emergency room",
                        "Do not delay seeking medical attention"
                    ],
                    red_flag_detected=True,
                    red_flag_symptom=red_flag
                ),
                conversation_complete=True
            )

        messages = []
        for msg in request.conversation_history:
            if isinstance(msg, dict):
                messages.append(Message(role=msg.get("role", "user"), content=msg.get("content", "")))
            elif isinstance(msg, Message):
                messages.append(msg)
            else:
                messages.append(Message(role=getattr(msg, "role", "user"), content=getattr(msg, "content", "")))

        messages.append(Message(role="user", content=request.message))
        conversation_history = [{"role": m.role, "content": m.content} for m in messages]
        triage_message = enhanced_message if request.symptom_data else request.message
        triage_result = llm_service.assess_triage(conversation_history, triage_message)

        disease_analysis = identify_fever_type(triage_message)
        if disease_analysis["confidence"] > 0.3:
            disease_recommendations = get_disease_recommendations(disease_analysis["likely_type"])
            if disease_recommendations:
                triage_result.recommended_next_steps = disease_recommendations + triage_result.recommended_next_steps
                triage_result.summary = (
                    f"{triage_result.summary} "
                    f"(Possible {disease_analysis['likely_type'].upper()} - "
                    f"{disease_analysis['confidence']*100:.0f}% confidence)"
                )

        if triage_result.red_flag_detected:
            response_message = get_red_flag_response(triage_result.red_flag_symptom or "red flag symptom")
            conversation_complete = True
        else:
            response_message = llm_service.generate_response(messages, conversation_history)
            if triage_result.next_question:
                response_message += f"\n\n{triage_result.next_question}"
            conversation_complete = triage_result.next_question is None

        updated_messages = [
            {"role": "user", "content": request.message, "timestamp": datetime.now().isoformat()},
            {"role": "assistant", "content": response_message, "timestamp": datetime.now().isoformat()}
        ]
        save_conversation(
            db=db,
            session_id=request.session_id,
            messages=updated_messages,
            triage_level=triage_result.triage_level.value,
            summary=triage_result.summary,
            red_flag=triage_result.red_flag_symptom
        )

        return ConversationResponse(
            session_id=request.session_id,
            message=response_message,
            triage_result=triage_result,
            conversation_complete=conversation_complete
        )

    except Exception as e:
        import traceback
        print("❌ ERROR in /api/triage:")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error processing triage request: {str(e)}")


# ------------------- SUMMARY ENDPOINT ------------------- #
@app.get("/api/summary/{session_id}", response_model=SummaryResponse)
async def get_summary(session_id: str, db: Session = Depends(get_db)):
    conversation = get_conversation(db, session_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    triage_level = TriageLevel(conversation.triage_level) if conversation.triage_level else TriageLevel.FOLLOW_UP
    recommended_steps = [
        "Monitor your symptoms",
        "Stay hydrated",
        "Get plenty of rest",
        "Consult a healthcare provider if symptoms persist"
    ]
    return SummaryResponse(
        session_id=session_id,
        summary=conversation.summary or "Fever-related symptoms discussed",
        triage_level=triage_level,
        recommended_next_steps=recommended_steps,
        conversation_count=len(conversation.messages) if conversation.messages else 0
    )


# ------------------- PROVIDERS ENDPOINT ------------------- #
@app.post("/api/providers", response_model=List[Provider])
async def get_healthcare_providers(request: ProviderRequest):
    try:
        return get_providers(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching providers: {str(e)}")


# ------------------- SESSION & PROVIDER STATUS ------------------- #
@app.post("/api/session")
async def create_session():
    return {"session_id": str(uuid.uuid4()), "message": "New session created"}


@app.get("/api/llm-providers")
async def get_llm_providers():
    openai_available = bool(settings.openai_api_key and settings.openai_api_key not in ["", "your_key_here", "your-api-key"])
    gemini_available = bool(settings.gemini_api_key and settings.gemini_api_key not in ["", "your_key_here", "your-api-key"])
    return {
        "providers": [
            {"id": "openai", "name": "OpenAI (GPT-4o Mini)", "available": openai_available},
            {"id": "gemini", "name": "Google Gemini 2.0 Flash", "available": gemini_available}
        ],
        "default": settings.llm_provider
    }


# ------------------- DEBUG API KEYS ------------------- #
@app.get("/api/debug/keys")
async def debug_api_keys():
    import os
    env_file_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    return {
        "openai_configured": bool(settings.openai_api_key and settings.openai_api_key not in ["", "your_key_here", "your-api-key"]),
        "gemini_configured": bool(settings.gemini_api_key and settings.gemini_api_key not in ["", "your_key_here", "your-api-key"]),
        "env_file_exists": os.path.exists(env_file_path)
    }


# ------------------- TEMPERATURE LOGGING ------------------- #
@app.post("/api/temperature")
async def log_temperature(session_id: str, temperature: float, unit: str = "F", notes: str = None, db: Session = Depends(get_db)):
    try:
        temp_log = save_temperature(db, session_id, temperature, unit, notes)
        return {
            "id": temp_log.id,
            "session_id": temp_log.session_id,
            "temperature": temp_log.temperature,
            "unit": temp_log.unit,
            "recorded_at": temp_log.recorded_at.isoformat(),
            "notes": temp_log.notes
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error logging temperature: {str(e)}")


@app.get("/api/temperature/{session_id}")
async def get_temperature_history_endpoint(session_id: str, db: Session = Depends(get_db)):
    try:
        temp_logs = get_temperature_history(db, session_id)
        return {
            "session_id": session_id,
            "temperatures": [
                {
                    "id": log.id,
                    "temperature": log.temperature,
                    "unit": log.unit,
                    "recorded_at": log.recorded_at.isoformat(),
                    "notes": log.notes
                } for log in temp_logs
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching temperature history: {str(e)}")


# ------------------- NEW BUTTON ENDPOINTS ------------------- #
class ChatRequest(BaseModel):
    message: str
    provider: str | None = None


@app.post("/chat")
async def chat_with_llm(request: ChatRequest):
    """Emergency or quick chat endpoint"""
    try:
        llm_service = get_llm_service(provider=request.provider or settings.llm_provider)
        messages = [{"role": "user", "content": request.message}]
        response = llm_service.generate_response(messages, messages)
        return {"reply": response}
    except Exception as e:
        return {"reply": f"⚠️ Error: Could not process request. {str(e)}"}


class LocationRequest(BaseModel):
    lat: float
    lon: float


@app.post("/find_doctor")
async def find_doctor(request: LocationRequest):
    """Find nearby clinics using OpenStreetMap API"""
    try:
        url = f"https://nominatim.openstreetmap.org/search?format=json&q=clinic&limit=5&lat={request.lat}&lon={request.lon}"
        headers = {"User-Agent": "HealthGuide/1.0 (contact@example.com)"}
        response = requests.get(url, headers=headers, timeout=10)
        results = response.json()
        clinics = [
            {
                "name": r.get("display_name", "Unknown Clinic").split(",")[0],
                "address": r.get("display_name", "Address not available"),
                "lat": r.get("lat"),
                "lon": r.get("lon")
            } for r in results
        ]
        return {"clinics": clinics}
    except Exception as e:
        return {"clinics": [], "error": f"Unable to fetch nearby clinics: {str(e)}"}


@app.post("/triage")
async def triage_simple(request: ChatRequest):
    """Simplified triage route for Add to Triage button"""
    try:
        llm_service = get_llm_service(provider=request.provider or settings.llm_provider)
        messages = [{"role": "user", "content": f"The user reports: {request.message}"}]
        response = llm_service.generate_response(messages, messages)
        return {"reply": response}
    except Exception as e:
        return {"reply": f"⚠️ Error: Could not process triage request. {str(e)}"}


# ------------------- APP RUNNER ------------------- #
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
