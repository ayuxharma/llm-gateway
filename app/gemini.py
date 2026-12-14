import os
from dataclasses import dataclass

from google import genai
from google.genai import types

MODEL = "gemini-3.1-flash-lite"


@dataclass
class GenerationResult:
    answer: str
    model: str
    prompt_tokens: int
    output_tokens: int
    thinking_tokens: int
    total_tokens: int


def generate_text(prompt: str, *, max_output_tokens: int = 256) -> GenerationResult:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY before calling Gemini.")

    with genai.Client(api_key=api_key) as client:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=max_output_tokens,
            ),
        )

    answer = response.text
    usage = response.usage_metadata

    if not answer:
        raise RuntimeError("Gemini returned no text.")
    if (
        usage is None
        or usage.prompt_token_count is None
        or usage.candidates_token_count is None
        or usage.total_token_count is None
    ):
        raise RuntimeError("Gemini did not return the required token counts.")

    return GenerationResult(
        answer=answer,
        model=response.model_version or MODEL,
        prompt_tokens=usage.prompt_token_count,
        output_tokens=usage.candidates_token_count,
        thinking_tokens=usage.thoughts_token_count or 0,
        total_tokens=usage.total_token_count,
    )


if __name__ == "__main__":
    result = generate_text("Explain what an API gateway does in one sentence.")
    print(f"Answer: {result.answer}")
    print(f"Model: {result.model}")
    print(f"Prompt tokens: {result.prompt_tokens}")
    print(f"Output tokens: {result.output_tokens}")
    print(f"Thinking tokens: {result.thinking_tokens}")
    print(f"Total tokens: {result.total_tokens}")