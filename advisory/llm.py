import openai
from django.conf import settings


def generate_chat_completion(messages, max_tokens=1500, temperature=0.5, response_format=None):
    """Call the configured LLM provider (Groq preferred, Together AI fallback) and return response text."""
    groq_key = getattr(settings, 'GROQ_API_KEY', None)
    together_key = getattr(settings, 'TOGETHER_AI_API_KEY', None)

    kwargs = {
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if response_format is not None:
        kwargs["response_format"] = response_format

    if groq_key:
        client = openai.OpenAI(
            api_key=groq_key,
            base_url="https://api.groq.com/openai/v1",
        )
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            extra_body={"reasoning_effort": "low"},
            **kwargs,
        )
    elif together_key:
        client = openai.OpenAI(
            api_key=together_key,
            base_url="https://api.together.xyz/v1",
        )
        response = client.chat.completions.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            **kwargs,
        )
    else:
        raise ValueError("No LLM API key configured (set GROQ_API_KEY or TOGETHER_AI_API_KEY).")

    content = response.choices[0].message.content
    if not content or not content.strip():
        raise ValueError("Empty response returned from LLM provider.")
    return content.strip()
