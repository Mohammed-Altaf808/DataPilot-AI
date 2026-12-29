import json


def build_profiling_prompt(df):
    if df.empty:
        raise ValueError("Dataset is empty.")

    total_rows = len(df)
    total_columns = len(df.columns)

    column_details = []

    for column in df.columns:
        details = {
            "column_name": str(column),
            "data_type": str(df[column].dtype),
            "missing_values": int(df[column].isna().sum()),
            "unique_values": int(df[column].nunique()),
            "sample_values": [
                str(value)
                for value in df[column].dropna().unique()[:3]
            ]
        }

        column_details.append(details)

    dataset_info = {
        "total_rows": total_rows,
        "total_columns": total_columns,
        "total_missing_values": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "columns": column_details
    }

    dataset_json = json.dumps(
        dataset_info,
        indent=2,
        ensure_ascii=False
    )

    prompt = f"""
Analyze the following dataset profile.

DATASET INFORMATION:
{dataset_json}

Return a JSON object with exactly these four keys:

{{
    "dataset_summary": "A short explanation of the dataset.",
    "data_quality_issues": [
        "List each observed data quality issue."
    ],
    "cleaning_recommendations": [
        "Suggest practical cleaning actions."
    ],
    "analysis_questions": [
        "Suggest useful business analysis questions."
    ]
}}

RULES:

1. Use only the provided dataset information.
2. Do not invent statistics or business facts.
3. Mention actual missing values and duplicate rows when present.
4. If no issues are visible, clearly say so.
5. Give practical recommendations.
6. Keep the language simple.
7. Return valid JSON only.
8. All four keys must be present.
9. Use lists for the last three fields.
"""

    return prompt