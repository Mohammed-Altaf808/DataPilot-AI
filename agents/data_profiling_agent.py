
from tools.ai_prompts import build_profiling_prompt
from tools.ollama_client import generate_structured_response


def run_data_profiling_agent(df):
    """
    Analyze a dataset using the local Ollama model
    and return a structured profiling report.
    """

    if df is None:
        raise ValueError("No dataset provided.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    # Step 1: Build the profiling prompt
    profiling_prompt = build_profiling_prompt(df)

    # Step 2: Generate structured AI response
    ai_report = generate_structured_response(
        profiling_prompt,
        system_prompt=(
            "You are DataPilot AI, a professional "
            "data quality analyst. "
            "Analyze the supplied dataset profile carefully. "
            "Return valid JSON with all required fields. "
            "Never invent dataset statistics."
        )
    )

    # Step 3: Return the report
    return ai_report
