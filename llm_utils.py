import os
import logging
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("warroom.llm")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")

_client = None

def _get_client() -> Groq:
    """Return a Groq client, creating it once on first call."""
    global _client
    if _client is not None:
        return _client

    if not GROQ_API_KEY:
        raise EnvironmentError(
            "GROQ_API_KEY not set. Copy .env.example to .env and add your key."
        )

    _client = Groq(api_key=GROQ_API_KEY)
    logger.info(f"LLM provider={LLM_PROVIDER} | model={LLM_MODEL}")
    return _client


def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
    """
    Send a prompt to the LLM and return the text response.
    All agent interactions go through this single function for traceability.
    """
    client = _get_client()

    logger.info(f"LLM call | model={LLM_MODEL} | system_prompt_len={len(system_prompt)} | user_prompt_len={len(user_prompt)}")

    response = client.chat.completions.create(
        model=LLM_MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    text = response.choices[0].message.content.strip()
    logger.info(f"LLM response | tokens_used={response.usage.total_tokens} | response_len={len(text)}")
    return text