from agents.supervisor_agent import choose_agent

requests = [
    "Remove missing values and duplicate rows",
    "Calculate total sales by region using SQL",
    "Find the top-performing product and explain sales trends"
]

for request in requests:

    print("\nUser Request:", request)

    decision = choose_agent(request)

    print("Selected Agent:", decision["selected_agent"])
    print("Reason:", decision["routing_reason"])