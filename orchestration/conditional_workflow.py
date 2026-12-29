
from typing import TypedDict, Any

import pandas as pd

from langgraph.graph import StateGraph, START, END

from agents.supervisor_agent import (
    supervisor_node,
    route_to_agent
)

from agents.cleaning_agent import run_cleaning_agent
from agents.sql_agent import run_sql_agent
from agents.analytics_agent import run_analytics_agent


# =========================================
# 1. WORKFLOW STATE
# =========================================

class WorkflowState(TypedDict, total=False):

    user_request: str
    selected_agent: str
    routing_reason: str
    result: str

    dataframe: Any
    cleaned_dataframe: Any
    cleaning_report: dict

    sql_query: str
    sql_explanation: str
    sql_result: Any

    analytics_result: Any


# =========================================
# 2. HELPER FUNCTION
# =========================================

def print_dataframe(data, title, limit=None):

    print(f"\n{title}:")

    if isinstance(data, pd.DataFrame):

        if not data.empty:

            if limit is not None:
                data = data.head(limit)

            print(data.to_string(index=False))

        else:
            print("No data available.")

    elif data is None:

        print("Not available.")

    else:

        print(data)


# =========================================
# 3. CLEANING AGENT NODE
# =========================================

def cleaning_agent(state):
    dataframe = state.get("dataframe")

    if dataframe is None:
        raise ValueError("Cleaning Agent requires a dataset.")

    response = run_cleaning_agent(dataframe)

    return {
        "cleaned_dataframe": response["cleaned_df"],
        "cleaning_report": response["cleaning_report"],
        "result": "Cleaning completed successfully."
    }


# =========================================
# 4. SQL AGENT NODE
# =========================================


def sql_agent(state):

    user_request = state.get("user_request")

    response = run_sql_agent(
        user_request=user_request,
        table_name="cleaned_data"
    )

    if not isinstance(response, dict):
        raise ValueError(
            "SQL Agent did not return a valid result."
        )

    return {
        "sql_query": response.get("sql_query"),
        "sql_explanation": response.get("explanation"),
        "sql_result": response.get("result"),
        "result": "SQL analysis completed successfully."
    }



# =========================================
# 5. ANALYTICS AGENT NODE
# =========================================


def analytics_agent(state):

    response = run_analytics_agent(
        table_name="cleaned_data"
    )

    if not isinstance(response, dict):
        raise ValueError(
            "Analytics Agent did not return a valid result."
        )

    return {
        "analytics_result": response,
        "result": "Analytics completed successfully."
    }



    # -------------------------------------
    # SALES-SPECIFIC ANALYTICS
    # -------------------------------------

    sales_kpis = response.get("sales_kpis")

    if sales_kpis is not None:

        print("\n========== SALES ANALYTICS ==========")

        print(
            f"Total Sales: {sales_kpis['total_sales']}"
        )

        print(
            f"Total Orders: {sales_kpis['total_orders']}"
        )

        print(
            f"Total Quantity: {sales_kpis['total_quantity']}"
        )

        print(
            f"Average Order Value: "
            f"{sales_kpis['average_order_value']}"
        )

        print(
            f"Top Product: {sales_kpis['top_product']}"
        )

        print(
            f"Best Region: {sales_kpis['best_region']}"
        )

        print_dataframe(
            sales_kpis.get("product_sales"),
            "Product Sales (Top 5)",
            limit=5
)

        print_dataframe(
            sales_kpis.get("region_sales"),
            "Regional Sales"
        )

    else:

        print(
            "\nSales-specific KPIs are not available "
            "for this dataset."
        )

    # -------------------------------------
    # AI INSIGHTS
    # -------------------------------------

    print("\n========== AI DATA INSIGHTS ==========")

    print(
        response.get(
            "ai_insights",
            "No AI insights available."
        )
    )

    return {
        "analytics_result": response,
        "result": "Business analytics completed successfully."
    }


# =========================================
# 6. BUILD LANGGRAPH WORKFLOW
# =========================================

workflow = StateGraph(WorkflowState)

workflow.add_node("supervisor", supervisor_node)
workflow.add_node("cleaning", cleaning_agent)
workflow.add_node("sql", sql_agent)
workflow.add_node("analytics", analytics_agent)

workflow.add_edge(START, "supervisor")

workflow.add_conditional_edges(
    "supervisor",
    route_to_agent,
    {
        "cleaning": "cleaning",
        "sql": "sql",
        "analytics": "analytics"
    }
)

workflow.add_edge("cleaning", END)
workflow.add_edge("sql", END)
workflow.add_edge("analytics", END)

app = workflow.compile()


# =========================================
# 7. TEST ALL THREE AGENTS
# =========================================

if __name__ == "__main__":

    print("\n========== TEST 1: CLEANING ==========")

    cleaning_state = {
        "user_request": (
            "Remove missing values and duplicate rows"
        ),
        "dataframe": pd.read_csv(
            "data/raw/sample_sales.csv"
        )
    }

    cleaning_response = app.invoke(cleaning_state)

    print("\nFinal Result:")
    print(cleaning_response["result"])

    print("\n========== TEST 2: SQL ==========")

    sql_state = {
        "user_request": "Calculate total sales by region"
    }

    sql_response = app.invoke(sql_state)

    print("\nFinal Result:")
    print(sql_response["result"])

    print("\n========== TEST 3: ANALYTICS ==========")

    analytics_state = {
        "user_request": (
            "Analyze product performance and regional revenue"
        )
    }

    analytics_response = app.invoke(analytics_state)

    print("\nFinal Result:")
    print(analytics_response["result"])
