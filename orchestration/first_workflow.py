
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


# 1. Define shared State
class DataState(TypedDict):
    message: str
    result: str


# 2. Create first Node
def first_node(state: DataState):
    print("First Node is running...")

    return {
        "result": "Data received successfully"
    }


# 3. Create second Node
def second_node(state: DataState):
    print("Second Node is running...")

    return {
        "result": state["result"] + " and processed successfully"
    }


# 4. Create workflow
workflow = StateGraph(DataState)

# 5. Add Nodes
workflow.add_node("first", first_node)
workflow.add_node("second", second_node)

# 6. Add Edges
workflow.add_edge(START, "first")
workflow.add_edge("first", "second")
workflow.add_edge("second", END)

# 7. Compile workflow
app = workflow.compile()


# 8. Run workflow
if __name__ == "__main__":

    initial_state = {
        "message": "Hello DataPilot AI",
        "result": ""
    }

    final_result = app.invoke(initial_state)

    print("\nFinal Result:")
    print(final_result)
