import logging
from typing import Optional, Dict, Any, List
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage
from langchain_core.language_models import BaseChatModel

# Import project settings
from config.settings import (
    GOOGLE_API_KEY, GROQ_API_KEY, PRIMARY_MODEL_NAME, FALLBACK_MODEL_NAME,
    TEMPERATURE, MAX_TOKENS, ENABLE_FALLBACK, QUOTA_ERROR_KEYWORDS
)

logger = logging.getLogger(__name__)

class ModelManager:
    """Manages multiple AI model providers with automatic fallback."""
    
    def __init__(self):
        self.primary_model = None
        self.fallback_model = None
        self.primary_with_tools = None
        self.fallback_with_tools = None
        self.current_provider = "primary"
        self.conversation_context = []
        self.tools = None
        
        self._initialize_models()
        # Default truncation settings
        self.max_history_messages = 14  # keep last 14 conversational messages + any system message
    
    def _initialize_models(self):
        """Initialize both primary and fallback models."""
        try:
            # Initialize Gemini (Primary)
            if GOOGLE_API_KEY:
                self.primary_model = ChatGoogleGenerativeAI(
                    model=PRIMARY_MODEL_NAME,
                    google_api_key=GOOGLE_API_KEY,
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_TOKENS
                )
                logger.info("✅ Gemini model initialized successfully")
            else:
                logger.warning("⚠️ Google API key not found")
            
            # Initialize Groq (Fallback)
            if GROQ_API_KEY and ENABLE_FALLBACK:
                self.fallback_model = ChatGroq(
                    model=FALLBACK_MODEL_NAME,
                    groq_api_key=GROQ_API_KEY,
                    temperature=TEMPERATURE,
                    max_tokens=MAX_TOKENS
                )
                logger.info("✅ Groq fallback model initialized successfully")
            else:
                logger.warning("⚠️ Groq API key not found or fallback disabled")
                
        except Exception as e:
            logger.error(f"❌ Error initializing models: {str(e)}")
    
    def _is_quota_error(self, error_message: str) -> bool:
        """Check if error is related to API quota/rate limits."""
        error_lower = error_message.lower()
        return any(keyword in error_lower for keyword in QUOTA_ERROR_KEYWORDS)
    
    def get_current_model(self) -> Optional[BaseChatModel]:
        """Get the currently active model."""
        if self.current_provider == "primary" and (self.primary_with_tools or self.primary_model):
            return self.primary_with_tools or self.primary_model
        elif self.current_provider == "fallback" and (self.fallback_with_tools or self.fallback_model):
            return self.fallback_with_tools or self.fallback_model
        return None

    def set_tools(self, tools: List[Any]):
        """Bind tools to both primary and fallback models."""
        self.tools = tools
        try:
            if self.primary_model:
                self.primary_with_tools = self.primary_model.bind_tools(tools)
            if self.fallback_model:
                self.fallback_with_tools = self.fallback_model.bind_tools(tools)
        except Exception as e:
            logger.warning(f"Failed to bind tools: {e}")
    
    def switch_to_fallback(self):
        """Switch to fallback model."""
        if self.fallback_model and self.current_provider != "fallback":
            self.current_provider = "fallback"
            logger.info("🔄 Switched to Groq fallback model")
            return True
        return False
    
    def invoke_with_fallback(self, messages: List[BaseMessage]) -> Any:
        """Invoke model with automatic fallback on quota errors."""
        # Store context for potential fallback
        self.conversation_context = messages
        # Truncate messages defensively to avoid oversized requests / TPM spikes
        safe_messages = self._truncate_messages(messages)
        
        # Try primary model first
        if self.current_provider == "primary" and (self.primary_with_tools or self.primary_model):
            try:
                logger.info("🤖 Using Gemini (Primary)")
                model = self.primary_with_tools or self.primary_model
                response = model.invoke(safe_messages)
                return response
            except Exception as e:
                error_msg = str(e)
                logger.error(f"❌ Gemini error: {error_msg}")
                
                # Check if it's a quota error and fallback is available
                if self._is_quota_error(error_msg) and self.switch_to_fallback():
                    logger.info("🔄 Quota exceeded, switching to Groq...")
                    return self._invoke_fallback(safe_messages)
                else:
                    raise e
        
        # Use fallback model
        elif self.current_provider == "fallback" and (self.fallback_with_tools or self.fallback_model):
            return self._invoke_fallback(safe_messages)
        
        else:
            raise Exception("No available models configured")
    
    def _invoke_fallback(self, messages: List[BaseMessage]) -> Any:
        """Invoke fallback model."""
        try:
            logger.info("🦙 Using Groq Llama (Fallback)")
            model = self.fallback_with_tools or self.fallback_model
            response = model.invoke(messages)
            return response
        except Exception as e:
            logger.error(f"❌ Groq fallback error: {str(e)}")
            raise e

    def _truncate_messages(self, messages: List[BaseMessage]) -> List[BaseMessage]:
        """Keep the first system message (if any) and the most recent N messages.
        This is a lightweight guard to avoid excessively large prompts and TPM overruns.
        """
        if not messages:
            return messages
        system_msgs = [m for m in messages if getattr(m, "type", "") == "system"]
        first_system = system_msgs[0] if system_msgs else None
        # Filter out the first system message from the rest to avoid duplication
        non_system = [m for m in messages if m is not first_system]
        tail = non_system[-self.max_history_messages:]
        result = [first_system] + tail if first_system else tail
        # Log truncation details (length only)
        try:
            logger.debug(f"Context truncated: total={len(messages)} -> sent={len(result)}")
        except Exception:
            pass
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """Get current model manager status."""
        return {
            "current_provider": self.current_provider,
            "primary_available": self.primary_model is not None,
            "fallback_available": self.fallback_model is not None,
            "fallback_enabled": ENABLE_FALLBACK,
            "current_model": (
                PRIMARY_MODEL_NAME if self.current_provider == "primary" 
                else FALLBACK_MODEL_NAME
            )
        }

# Global model manager instance
model_manager = ModelManager()