import os
from langchain.chat_models import init_chat_model

def get_chat_model():
    """Create a provider-agnostic LangChain chat model from environment config."""
    model_name = os.getenv("LLM_MODEL", "openai:gpt-4o-mini")
    temperature = float(os.getenv("LLM_TEMPERATURE", "0"))
    timeout = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))
    return init_chat_model(model_name, temperature=temperature, timeout=timeout)
