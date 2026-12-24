import json

from app.llm.errors import InvalidOutput


def extract_json(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    try:
        json.loads(cleaned)
    except json.JSONDecodeError as error:
        raise InvalidOutput("Model zwrocil niepoprawny JSON.") from error
    return cleaned