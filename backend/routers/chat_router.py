"""Chat router - AI chat with OpenAI integration."""
from fastapi import APIRouter, HTTPException, Depends, Header
from database import db
from auth import get_current_user
from services.helpers import get_app_config
from routers.shop_config_router import get_shop_faq_responses
from datetime import datetime, timezone, date
from typing import Optional
import uuid
import os
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])


async def get_business_config():
    """Get business configuration from database (legacy fallback)."""
    config = await db.settings.find_one({"type": "business_config"}, {"_id": 0})
    if not config:
        return {}
    return config


async def get_faq_response(keyword: str, shop_id: str = None) -> str:
    """
    Get FAQ response for a keyword.
    
    Uses shop-specific FAQ if shop_id provided, falls back to global.
    """
    if shop_id:
        faq = await get_shop_faq_responses(shop_id)
    else:
        config = await get_business_config()
        faq = config.get("faq_responses", {})
    
    keyword_lower = keyword.lower()
    for key, response in faq.items():
        if key in keyword_lower:
            return response
    return None


async def check_ai_limit(user_id: str) -> tuple:
    """Check if user has exceeded daily AI limit. Returns (allowed, remaining, limit)."""
    config = await get_app_config()
    if not config.get("ai_enabled", True):
        return False, 0, 0
    
    daily_limit = config.get("ai_daily_limit", 3)
    today = date.today().isoformat()
    
    usage = await db.ai_usage.find_one({"user_id": user_id, "date": today})
    used = usage.get("count", 0) if usage else 0
    
    return used < daily_limit, daily_limit - used, daily_limit


async def increment_ai_usage(user_id: str):
    """Increment user's AI usage count for today."""
    today = date.today().isoformat()
    await db.ai_usage.update_one(
        {"user_id": user_id, "date": today},
        {"$inc": {"count": 1}, "$setOnInsert": {"created_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )


@router.get("/chat/usage")
async def get_chat_usage(current_user: dict = Depends(get_current_user)):
    """Get user's AI chat usage for today."""
    config = await get_app_config()
    today = date.today().isoformat()
    
    usage = await db.ai_usage.find_one({"user_id": current_user["user_id"], "date": today})
    used = usage.get("count", 0) if usage else 0
    limit = config.get("ai_daily_limit", 3)
    ai_enabled = config.get("ai_enabled", True)
    
    return {
        "used": used,
        "limit": limit,
        "remaining": max(0, limit - used),
        "enabled": ai_enabled,
        "ai_enabled": ai_enabled  # For frontend compatibility
    }


@router.get("/chat/faq")
async def get_faq_list(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """Get list of FAQ topics (optionally shop-specific)."""
    if x_shop_id:
        faq = await get_shop_faq_responses(x_shop_id)
    else:
        config = await get_business_config()
        faq = config.get("faq_responses", {})
    return {"topics": list(faq.keys())}


@router.post("/chat")
async def chat_with_ai(
    message_data: dict, 
    current_user: dict = Depends(get_current_user),
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """Chat with AI assistant (optionally shop-scoped)."""
    message = message_data.get("message", "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message required")
    
    # Check for FAQ match first (doesn't count against limit)
    # Use shop-specific FAQ if shop_id provided
    faq_response = await get_faq_response(message, x_shop_id)
    if faq_response:
        return {"response": faq_response, "source": "faq"}
    
    # Check AI limit
    allowed, remaining, limit = await check_ai_limit(current_user["user_id"])
    if not allowed:
        if limit == 0:
            return {"response": "AI chat is currently disabled. Please contact support.", "source": "system"}
        return {
            "response": f"You've reached your daily limit of {limit} AI questions. Try again tomorrow or check our FAQ!",
            "source": "limit"
        }
    
    # Call OpenAI
    try:
        from emergentintegrations.llm.chat import chat, Message, Model
        
        system_prompt = """You are a helpful aquarium care assistant for Aquaworld Nature Gallery in Thane, India.
        
You help customers with:
- Fish care and health advice
- Tank maintenance tips
- Equipment recommendations
- General aquarium questions

Keep responses helpful, friendly, and concise (under 150 words).
If asked about services or prices, mention they can book through our app.
For emergencies, suggest they contact us directly or book a maintenance visit."""

        messages = [Message(role="user", content=message)]
        
        response = await chat(
            model=Model.GPT_5_2,
            messages=messages,
            system_prompt=system_prompt,
            api_key=os.environ.get("EMERGENT_LLM_KEY")
        )
        
        # Increment usage
        await increment_ai_usage(current_user["user_id"])
        
        # Store in chat history
        await db.chat_history.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": current_user["user_id"],
            "message": message,
            "response": response,
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        
        return {"response": response, "source": "ai", "remaining": remaining - 1}
        
    except Exception as e:
        logger.error(f"AI chat error: {e}")
        return {
            "response": "I'm having trouble connecting right now. Please try again later or check our FAQ for common questions.",
            "source": "error"
        }


@router.get("/chat/history")
async def get_chat_history(current_user: dict = Depends(get_current_user)):
    """Get user's chat history."""
    history = await db.chat_history.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return history
