from agents.sql_agent import run_sql_agent


if __name__ == "__main__":

    user_request = "Calculate total sales by region"

    print("\nUser Request:", user_request)

    result = run_sql_agent(user_request)

    print("\nGenerated SQL:")
    print(result["sql_query"])

    print("\nExplanation:")
    print(result["explanation"])

    print("\nQuery Results:")
    print(result["result"].to_string(index=False))

    print("\nRows Returned:", result["row_count"])