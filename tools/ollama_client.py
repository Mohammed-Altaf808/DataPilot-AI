import json
import ollama

MODEL_NAME = "qwen2.5:1.5b"


def check_ollama_connection():
    try:
        ollama.show(MODEL_NAME)
        return True, "Ollama connected successfully!"
    except Exception as e:
        return False, str(e)


def generate_ai_response(prompt, system_prompt=None):
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if system_prompt is None:
        system_prompt = (
            "You are DataPilot AI, a helpful data analytics assistant. "
            "Give accurate, structured and simple answers."
        )

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        options={"temperature": 0.2}
    )

    return response.message.content


def generate_structured_response(prompt, system_prompt=None):
    """
    Generate a JSON response from Ollama and convert it
    into a Python dictionary.
    """

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if system_prompt is None:
        system_prompt = (
            "You are DataPilot AI, a data analytics assistant. "
            "Return only valid JSON. Do not include Markdown "
            "code fences or explanations outside the JSON."
        )

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        format="json",
        options={"temperature": 0.1}
    )

    response_text = response.message.content

    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Ollama returned invalid JSON: {e}"
        ) from e

    if not isinstance(result, dict):
        raise ValueError("AI response must be a JSON object.")

    required_fields = {
        "dataset_summary": str,
        "data_quality_issues": list,
        "cleaning_recommendations": list,
        "analysis_questions": list
    }

    for field, expected_type in required_fields.items():
        if field not in result:
            raise ValueError(f"AI response is missing: {field}")

        if not isinstance(result[field], expected_type):
            raise ValueError(
                f"Invalid data type for {field}. "
                f"Expected {expected_type.__name__}."
            )

    return result