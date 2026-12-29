
import json

from tools.database import read_table

from tools.kpi_calculator import (
    calculate_general_kpis,
    calculate_sales_kpis
)

from tools.ollama_client import generate_ai_response


# =========================================
# ANALYTICS AGENT
# =========================================

def run_analytics_agent(table_name="cleaned_data"):

    # 1. Read dataset from SQLite
    df = read_table(table_name)

    if df.empty:
        raise ValueError("Dataset is empty.")

    # 2. Calculate general analytics
    general_kpis = calculate_general_kpis(df)

    # 3. Check whether sales analytics is possible
    # required_sales_columns = [
    #     "order_id",
    #     "quantity",
    #     "unit_price",
    #     "product",
    #     "region"
    # ]

    # has_sales_columns = all(
    #     column in df.columns
    #     for column in required_sales_columns
    # )

    # sales_kpis = None
    sales_kpis = None

    try:
        sales_kpis = calculate_sales_kpis(df)

    except ValueError as e:
        if "Sales analytics requires these fields" in str(e):
            sales_kpis = None
        else:
            raise

    # if has_sales_columns:

    #     sales_kpis = calculate_sales_kpis(df)

    # 4. Prepare dataset information for AI
    dataset_info = {
        "rows": general_kpis["total_rows"],
        "columns": general_kpis["total_columns"],
        "missing_values": general_kpis["missing_values"],
        "duplicate_rows": general_kpis["duplicate_rows"],
        "column_information": (
            general_kpis["column_information"]
            .to_dict(orient="records")
        ),
        "numeric_summary": (
            general_kpis["numeric_summary"]
            .to_dict(orient="records")
        ),
        "categorical_summary": (
            general_kpis["categorical_summary"]
            .to_dict(orient="records")
        )
    }

    if sales_kpis is not None:

        dataset_info["sales_metrics"] = {
            "total_sales": sales_kpis["total_sales"],
            "total_orders": sales_kpis["total_orders"],
            "total_quantity": sales_kpis["total_quantity"],
            "average_order_value": (
                sales_kpis["average_order_value"]
            ),
            "top_product": sales_kpis["top_product"],
            "best_region": sales_kpis["best_region"]
        }

    # 5. Build AI prompt
    prompt = f"""
You are DataPilot AI's General Data Analytics Agent.

Analyze the following dataset information:

{json.dumps(dataset_info, indent=2, default=str)}

Your tasks:

1. Explain the important patterns in this dataset.
2. Identify useful numerical observations.
3. Explain important categorical distributions.
4. Identify missing values and duplicate row concerns.
5. Suggest useful business or analytical questions.
6. Recommend further analysis where appropriate.

Rules:

- Use only information supported by the supplied data.
- Never invent numerical values.
- Do not assume what the dataset represents.
- Do not claim trends without time-based evidence.
- Do not make unsupported predictions.
- Clearly distinguish observations from recommendations.
- Use simple, professional English.
- If information is insufficient, say so.
"""

    # 6. Generate AI insights
    insights = generate_ai_response(
        prompt=prompt,
        system_prompt=(
            "You are DataPilot AI's General Data Analytics Agent. "
            "Analyze different types of datasets. "
            "Use verified statistics only. "
            "Never invent facts or numerical values."
        )
    )

    # 7. Return general analytics
    result = {
        "analysis_type": (
            "sales_and_general"
            if sales_kpis is not None
            else "general"
        ),

        "total_rows": general_kpis["total_rows"],
        "total_columns": general_kpis["total_columns"],
        "missing_values": general_kpis["missing_values"],
        "duplicate_rows": general_kpis["duplicate_rows"],

        "column_information": (
            general_kpis["column_information"]
        ),

        "numeric_summary": (
            general_kpis["numeric_summary"]
        ),

        "categorical_summary": (
            general_kpis["categorical_summary"]
        ),

        "numeric_columns": general_kpis["numeric_columns"],
        "categorical_columns": general_kpis["categorical_columns"],

        "ai_insights": insights,

        # Preserve the sales fields for compatible datasets.
        "sales_kpis": sales_kpis,

        "total_sales": (
            sales_kpis["total_sales"]
            if sales_kpis else None
        ),

        "total_orders": (
            sales_kpis["total_orders"]
            if sales_kpis else None
        ),

        "total_quantity": (
            sales_kpis["total_quantity"]
            if sales_kpis else None
        ),

        "average_order_value": (
            sales_kpis["average_order_value"]
            if sales_kpis else None
        ),

        "top_product": (
            sales_kpis["top_product"]
            if sales_kpis else None
        ),

        "best_region": (
            sales_kpis["best_region"]
            if sales_kpis else None
        ),

        "product_sales": (
            sales_kpis["product_sales"]
            if sales_kpis else None
        ),

        "region_sales": (
            sales_kpis["region_sales"]
            if sales_kpis else None
        )
    }

    return result
