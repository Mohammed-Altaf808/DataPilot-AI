
from agents.analytics_agent import run_analytics_agent


def print_dataframe(data, title, limit=None):

    print(f"\n{title}:")

    if data is None:
        print("Not available.")

    elif data.empty:
        print("No data available.")

    else:

        if limit is not None:
            data = data.head(limit)

        print(data.to_string(index=False))


if __name__ == "__main__":

    print("\nRunning Analytics Agent...\n")

    result = run_analytics_agent(
        table_name="cleaned_data"
    )

    # General analytics
    print("\n========== GENERAL DATA ANALYTICS ==========")

    print("Total Rows:", result["total_rows"])
    print("Total Columns:", result["total_columns"])
    print("Missing Values:", result["missing_values"])
    print("Duplicate Rows:", result["duplicate_rows"])

    print_dataframe(
        result["column_information"],
        "Column Information"
    )

    print_dataframe(
        result["numeric_summary"],
        "Numerical Summary"
    )

    print_dataframe(
        result["categorical_summary"],
        "Categorical Summary"
    )

    # Sales-specific analytics
    sales_kpis = result.get("sales_kpis")

    if sales_kpis is not None:

        print("\n========== SALES ANALYTICS ==========")

        print("Total Sales:", sales_kpis["total_sales"])
        print("Total Orders:", sales_kpis["total_orders"])
        print("Total Quantity:", sales_kpis["total_quantity"])
        print(
            "Average Order Value:",
            sales_kpis["average_order_value"]
        )
        print("Top Product:", sales_kpis["top_product"])
        
        print("Best Region:", sales_kpis["best_region"])

        print_dataframe(
            sales_kpis["product_sales"],
            "Product Sales (Top 5)",
            limit=5
        )

        print_dataframe(
            sales_kpis["region_sales"],
            "Regional Sales"
        )

    else:

        print("\nSales-specific KPIs are not available.")
        print("General analytics is still working.")

    # AI insights
    print("\n========== AI DATA INSIGHTS ==========")

    print(result.get("ai_insights", "No insights available."))

    print("\nAnalytics Agent Test Completed.")
