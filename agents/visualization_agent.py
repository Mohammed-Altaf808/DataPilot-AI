
import json
import re

import pandas as pd
import plotly.express as px

from tools.ollama_client import generate_ai_response


# -----------------------------------------
# EXISTING PRODUCT SALES CHART
# -----------------------------------------


def create_product_sales_chart(product_sales):

    if product_sales is None or product_sales.empty:
        raise ValueError("No product sales data available.")

    required_columns = ["product", "total_sales"]

    missing_columns = [
        col for col in required_columns
        if col not in product_sales.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Product sales data is missing columns: {missing_columns}"
        )

    fig = px.bar(
        product_sales.head(10),
        x="product",
        y="total_sales",
        title="Product-wise Sales",
        labels={
            "product": "Product",
            "total_sales": "Total Sales"
        },
        text="total_sales"
    )

    fig.update_layout(
        xaxis_title="Product",
        yaxis_title="Total Sales",
        template="plotly_white",
        xaxis_tickangle=-45
    )

    return fig



# -----------------------------------------
# EXISTING REGION SALES CHART
# -----------------------------------------

def create_region_sales_chart(region_sales):

    if region_sales is None or region_sales.empty:
        raise ValueError("No regional sales data available.")

    fig = px.bar(
        region_sales,
        x="region",
        y="total_sales",
        title="Regional Sales Performance",
        labels={
            "region": "Region",
            "total_sales": "Total Sales"
        },
        text="total_sales"
    )

    fig.update_layout(
        xaxis_title="Region",
        yaxis_title="Total Sales",
        template="plotly_white"
    )

    return fig


# -----------------------------------------
# AI VISUALIZATION RECOMMENDATION
# -----------------------------------------

def recommend_visualizations(df):

    if df is None or df.empty:
        raise ValueError("Dataset is empty.")

    # Get dataset information
    column_info = []

    for column in df.columns:

        column_info.append({
            "column": str(column),
            "data_type": str(df[column].dtype),
            "unique_values": int(df[column].nunique()),
            "sample_values": [
                str(value)
                for value in df[column].dropna().head(5)
            ]
        })

    dataset_info = {
        "rows": len(df),
        "columns": len(df.columns),
        "column_information": column_info
    }

    prompt = f"""
You are an expert data visualization assistant.

Analyze the following dataset information:

{json.dumps(dataset_info, indent=2)}

Your task is to recommend 3 to 5 useful visualizations.

Available chart types:
1. bar
2. line
3. scatter
4. pie
5. histogram

Rules:

- Recommend charts based on actual column names.
- Use numeric columns for numerical analysis.
- Use categorical columns for grouping.
- Use date columns for time-based analysis.
- Do not invent column names.
- Do not recommend unnecessary charts.
- Do not recommend pie charts for columns with too many categories.
- Use histogram for numeric distributions.
- Use scatter for relationships between two numeric columns.
- Include a short business explanation for each recommendation.

Return ONLY valid JSON in this exact format:

{{
    "recommendations": [
        {{
            "chart_type": "bar",
            "x_column": "department",
            "y_column": "salary",
            "title": "Average Salary by Department",
            "aggregation": "mean",
            "reason": "Compare average salaries across departments."
        }}
    ]
}}

Aggregation options:
sum, mean, count, none

For histogram, use y_column as null and aggregation as none.

For pie, use aggregation count or sum.

For scatter, use aggregation none.

For line, use aggregation sum, mean, or none.
"""

    response = generate_ai_response(
        prompt=prompt,
        system_prompt=(
            "You are DataPilot AI's Visualization Recommendation Agent. "
            "Return only valid JSON. Never invent dataset columns."
        )
    )

    # Extract JSON safely
    try:

        json_match = re.search(
            r"\{.*\}",
            response,
            re.DOTALL
        )

        if not json_match:
            raise ValueError("AI did not return valid JSON.")

        result = json.loads(json_match.group())

        recommendations = result.get("recommendations", [])

        if not isinstance(recommendations, list):
            raise ValueError("Invalid recommendation format.")

        return validate_recommendations(df, recommendations)

    except (json.JSONDecodeError, ValueError, TypeError) as e:

        raise ValueError(
            f"Could not process AI recommendations: {e}"
        )


# -----------------------------------------
# VALIDATE AI RECOMMENDATIONS
# -----------------------------------------

def validate_recommendations(df, recommendations):

    valid_types = [
        "bar",
        "line",
        "scatter",
        "pie",
        "histogram"
    ]

    valid_aggregations = [
        "sum",
        "mean",
        "count",
        "none"
    ]

    validated = []

    for item in recommendations:

        if not isinstance(item, dict):
            continue

        chart_type = str(
            item.get("chart_type", "")
        ).lower()

        x_column = item.get("x_column")
        y_column = item.get("y_column")

        aggregation = str(
            item.get("aggregation", "none")
        ).lower()

        title = str(
            item.get("title", "Recommended Visualization")
        )[:100]

        reason = str(
            item.get("reason", "")
        )[:300]

        # Validate chart type
        if chart_type not in valid_types:
            continue

        # Validate aggregation
        if aggregation not in valid_aggregations:
            continue

        # Validate x column
        if x_column not in df.columns:
            continue

        # Validate numeric column when required
        if chart_type != "histogram":

            if y_column not in df.columns:
                continue

        # Check chart-specific column types
        if chart_type in ["bar", "line", "pie"]:

            if chart_type == "pie":
                if aggregation not in ["sum", "count"]:
                    continue
            elif aggregation not in ["sum", "mean", "count", "none"]:
                continue

        if chart_type == "scatter":

            if aggregation != "none":
                continue

            if not pd.api.types.is_numeric_dtype(df[x_column]):
                continue

            if not pd.api.types.is_numeric_dtype(df[y_column]):
                continue

        if chart_type == "histogram":

            if not pd.api.types.is_numeric_dtype(df[x_column]):
                continue

        if chart_type in ["bar", "line", "pie"]:

            if aggregation != "count":

                if not pd.api.types.is_numeric_dtype(df[y_column]):
                    continue

        validated.append({
            "chart_type": chart_type,
            "x_column": x_column,
            "y_column": y_column,
            "title": title,
            "aggregation": aggregation,
            "reason": reason
        })

    if not validated:
        raise ValueError(
            "AI could not recommend any valid charts for this dataset."
        )

    return validated[:5]


# -----------------------------------------
# GENERATE RECOMMENDED PLOTLY CHARTS
# -----------------------------------------

def create_recommended_chart(df, recommendation):

    chart_type = recommendation["chart_type"]

    x = recommendation["x_column"]
    y = recommendation["y_column"]

    title = recommendation["title"]

    aggregation = recommendation["aggregation"]

    data = df.copy()

    if chart_type == "histogram":

        fig = px.histogram(
            data,
            x=x,
            title=title,
            template="plotly_white"
        )

    elif chart_type == "scatter":

        fig = px.scatter(
            data,
            x=x,
            y=y,
            title=title,
            template="plotly_white"
        )

    else:

        if aggregation == "none":

            chart_data = data[[x, y]].dropna()

        else:

            if aggregation == "count":

                chart_data = (
                    data.groupby(x, dropna=True)
                    .size()
                    .reset_index(name="count")
                )

                y = "count"

            else:

                chart_data = (
                    data.groupby(x, dropna=True)[y]
                    .agg(aggregation)
                    .reset_index()
                )

        if chart_type == "bar":

            fig = px.bar(
                chart_data,
                x=x,
                y=y,
                title=title,
                text_auto=True,
                template="plotly_white"
            )

        elif chart_type == "line":

            fig = px.line(
                chart_data,
                x=x,
                y=y,
                title=title,
                markers=True,
                template="plotly_white"
            )

        elif chart_type == "pie":

            fig = px.pie(
                chart_data,
                names=x,
                values=y,
                title=title,
                template="plotly_white"
            )

        else:

            raise ValueError("Unsupported chart type.")

    fig.update_layout(
        title_x=0.5
    )

    return fig


# -----------------------------------------
# GENERATE ALL RECOMMENDED CHARTS
# -----------------------------------------

def generate_visualizations(df):

    recommendations = recommend_visualizations(df)

    charts = []

    for recommendation in recommendations:

        try:

            fig = create_recommended_chart(
                df,
                recommendation
            )

            charts.append({
                "recommendation": recommendation,
                "figure": fig
            })

        except Exception as e:

            charts.append({
                "recommendation": recommendation,
                "error": str(e)
            })

    return charts
