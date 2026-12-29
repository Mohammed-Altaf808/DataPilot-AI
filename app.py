
import io
import hashlib
import pandas as pd
import streamlit as st

from tools.data_cleaner import clean_missing_values
from tools.data_profiler import profile_dataframe
from tools.data_validator import validate_data_types
from tools.data_converter import convert_column
from tools.error_handler import generate_error_report
from tools.database import (
    save_dataframe_to_sqlite,
    get_database_tables,
    read_table,
    execute_sql_query
)
from tools.kpi_calculator import calculate_sales_kpis
from tools.ollama_client import (
    check_ollama_connection,
    generate_ai_response,
    generate_structured_response
)
from tools.ai_prompts import build_profiling_prompt
from agents.data_profiling_agent import run_data_profiling_agent
from orchestration.conditional_workflow import app as datapilot_workflow
from agents.visualization_agent import (
    create_product_sales_chart,
    create_region_sales_chart,
    generate_visualizations
)

# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="DataPilot AI",
    page_icon="📊",
    layout="wide"
)

st.title("📊 DataPilot AI")
st.caption("Your local AI-powered Data Analytics platform")

st.sidebar.title("Navigation")
st.sidebar.info("Milestone 1: Data Processing")


# ---------------------------------
# DATA UPLOAD
# ---------------------------------

st.header("Upload your dataset")

st.write(
    "Upload a CSV or Excel file to begin your data analysis workflow."
)

uploaded_file = st.file_uploader(
    "Choose your dataset",
    type=["csv", "xlsx", "xls"]
)


if uploaded_file is not None:

    try:

        # ---------------------------------
        # READ DATASET
        # ---------------------------------

        file_bytes = uploaded_file.getvalue()
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        file_name = uploaded_file.name.lower()

        selected_sheet = ""

        if file_name.endswith(".csv"):

            try:
                df = pd.read_csv(
                    io.BytesIO(file_bytes),
                    encoding="utf-8"
                )

            except UnicodeDecodeError:
                df = pd.read_csv(
                    io.BytesIO(file_bytes),
                    encoding="cp1252"
                )

        else:

            excel_data = pd.read_excel(
                io.BytesIO(file_bytes),
                sheet_name=None
            )

            sheet_names = list(excel_data.keys())

            selected_sheet = st.selectbox(
                "Select Excel sheet",
                sheet_names,
                key="excel_sheet"
            )

            df = excel_data[selected_sheet]

        # ---------------------------------
        # DATASET IDENTITY
        # ---------------------------------

        source_signature = (
            file_hash,
            selected_sheet
        )

        # ---------------------------------
        # RESET OLD RESULTS FOR NEW DATASET
        # ---------------------------------

        if st.session_state.get("source_signature") != source_signature:

            keys_to_reset = [
                "original_df",
                "type_converted_df",
                "conversion_preview_df",
                "conversion_error_report",
                "conversion_preview_column",
                "conversion_preview_type",
                "conversion_preview",
                "conversion_approved",
                "cleaned_df",
                "final_df",
                "final_preview",
                "final_approved",
                "preview_signature",
                "database_saved",
                "sql_query_result",
                "sql_query_used",
                "kpi_results",
                "kpi_table_used",
                "workflow_result",
                "ai_visualization_results",
                "ai_profiling_report_json",
            ]

            for key in keys_to_reset:
                st.session_state.pop(key, None)

            st.session_state["source_signature"] = source_signature

            # Preserve original uploaded dataset
            st.session_state["original_df"] = df.copy(deep=True)

        # Always retrieve preserved original data
        original_df = st.session_state["original_df"].copy(deep=True)

        # Use approved conversions as working data
        working_df = st.session_state.get(
            "type_converted_df",
            original_df
        ).copy(deep=True)

        st.success("Dataset uploaded successfully!")

        if original_df.empty or original_df.shape[1] == 0:

            st.warning("The uploaded dataset is empty.")

        else:

            # ---------------------------------
            # DATASET OVERVIEW
            # ---------------------------------

            st.divider()
            st.header("Dataset Overview")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Rows",
                f"{original_df.shape[0]:,}"
            )

            col2.metric(
                "Total Columns",
                f"{original_df.shape[1]:,}"
            )

            col3.metric(
                "Total Cells",
                f"{original_df.size:,}"
            )

            st.subheader("Original Dataset Preview")

            st.dataframe(
                original_df.head(10),
                width="stretch"
            )

            # ---------------------------------
            # DATA QUALITY REPORT
            # ---------------------------------

            profile = profile_dataframe(original_df)

            st.divider()
            st.header("Data Quality Report")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Rows",
                f"{profile['total_rows']:,}"
            )

            col2.metric(
                "Total Columns",
                f"{profile['total_columns']:,}"
            )

            col3.metric(
                "Missing Values",
                f"{profile['total_missing']:,}"
            )

            col4.metric(
                "Duplicate Rows",
                f"{profile['duplicate_rows']:,}"
            )

            st.metric(
                "Dataset Completeness",
                f"{profile['completeness']}%"
            )

            st.subheader("Column Analysis")

            st.dataframe(
                profile["column_profile"],
                width="stretch"
            )

            st.subheader("Statistical Summary")

            statistical_summary = original_df.describe(include="all").T

            # Convert mixed values, including timestamps, to display-safe text.
            statistical_summary = statistical_summary.map(
                lambda value: str(value) if pd.notna(value) else ""
            )

            st.dataframe(
                statistical_summary,
                width="stretch"
            )

            # ---------------------------------
            # DATA TYPE VALIDATION
            # ---------------------------------

            st.divider()
            st.header("Data Type Validation")

            validation_report = validate_data_types(working_df)

            st.write(
                "Review the current data types and suggested conversions."
            )

            st.dataframe(
                validation_report,
                width="stretch"
            )

            conversion_count = int(
                validation_report["Needs Conversion"].sum()
            )

            if conversion_count > 0:

                st.warning(
                    f"{conversion_count} column(s) may need data type conversion."
                )

            else:

                st.success(
                    "No obvious data type conversions detected."
                )

            # ---------------------------------
            # DATA TYPE CONVERSION
            # ---------------------------------

            st.divider()
            st.header("Data Type Conversion")

            st.write(
                "Select a column and convert it into the required data type."
            )

            column = st.selectbox(
                "Select Column",
                working_df.columns.tolist(),
                key="conversion_column"
            )

            target_type = st.selectbox(
                "Select Target Data Type",
                ["Numeric", "Datetime", "Text"],
                key="conversion_target"
            )

            if st.button("Preview Conversion"):

                converted_df, conversion_errors = convert_column(
                    working_df,
                    column,
                    target_type
                )

                st.session_state["conversion_preview_df"] = converted_df

                st.session_state["conversion_error_report"] = (
                    conversion_errors
                )

                st.session_state["conversion_preview_column"] = column

                st.session_state["conversion_preview_type"] = target_type

                st.session_state["conversion_preview"] = True

                st.session_state["conversion_approved"] = False

            # Show conversion preview only when it exists
            if (
    st.session_state.get("conversion_preview", False)
    and st.session_state.get("conversion_preview_column") == column
    and st.session_state.get("conversion_preview_type") == target_type
):

                converted_df = st.session_state["conversion_preview_df"]

                conversion_errors = st.session_state[
                    "conversion_error_report"
                ]

                st.subheader("Conversion Results")

                st.write(
                    "Column:",
                    st.session_state["conversion_preview_column"]
                )

                st.write(
                    "Target Type:",
                    st.session_state["conversion_preview_type"]
                )

                st.metric(
                    "Invalid Values",
                    len(conversion_errors)
                )

                if not conversion_errors.empty:

                    st.warning(
                        "Some values could not be converted. "
                        "Review the invalid value report before approval."
                    )

                    st.subheader("Invalid Value Report")

                    st.dataframe(
                        conversion_errors,
                        width="stretch"
                    )

                else:

                    st.success(
                        "All non-missing values converted successfully!"
                    )

                st.subheader("Converted Dataset Preview")

                st.dataframe(
                    converted_df,
                    width="stretch"
                )

                if not st.session_state.get(
                    "conversion_approved",
                    False
                ):

                    if st.button("Approve Conversion"):

                        st.session_state["type_converted_df"] = (
                            converted_df.copy(deep=True)
                        )

                        st.session_state["conversion_approved"] = True

                        # Previous cleaning preview is now outdated
                        st.session_state["final_preview"] = False
                        st.session_state["final_approved"] = False

                        st.rerun()

                else:

                    st.success("Conversion approved successfully!")

            # ---------------------------------
            # CENTRALIZED ERROR MANAGEMENT
            # ---------------------------------

            st.divider()
            st.header("Centralized Error Management")

            st.write(
                "Identify missing values, duplicates, invalid numbers, "
                "invalid dates, and empty text values."
            )

            error_report = generate_error_report(working_df)

            if error_report.empty:

                st.success("No data quality errors detected!")

            else:

                st.warning(
                    f"Found {len(error_report)} data quality issues."
                )

                st.subheader("Error Summary")

                error_summary = (
                    error_report["Issue"]
                    .value_counts()
                    .reset_index()
                )

                error_summary.columns = ["Issue", "Count"]

                st.dataframe(
                    error_summary,
                    width="stretch"
                )

                st.subheader("Detailed Error Report")

                st.dataframe(
                    error_report,
                    width="stretch"
                )

            # ---------------------------------
            # DATA CLEANING
            # ---------------------------------

            st.divider()
            st.header("Data Cleaning")

            missing_columns = working_df.columns[
                working_df.isnull().any()
            ].tolist()

            strategies = {}

            if missing_columns:

                st.write(
                    "Choose how to handle missing values."
                )

                for column_name in missing_columns:

                    st.subheader(str(column_name))

                    strategy = st.selectbox(
                        f"Strategy for {column_name}",
                        [
                            "Skip",
                            "Mean",
                            "Median",
                            "Mode",
                            "Drop rows"
                        ],
                        key=f"clean_{column_name}"
                    )

                    if strategy != "Skip":

                        strategies[column_name] = (
                            "drop"
                            if strategy == "Drop rows"
                            else strategy.lower()
                        )

            else:

                st.success("No missing values detected!")

            # ---------------------------------
            # DUPLICATE DETECTION
            # ---------------------------------

            original_duplicate_count = int(
                working_df.duplicated().sum()
            )

            st.subheader("Duplicate Detection")

            st.metric(
                "Duplicate Rows",
                original_duplicate_count
            )

            if original_duplicate_count > 0:

                st.write("Duplicate records:")

                st.dataframe(
                    working_df[
                        working_df.duplicated(keep=False)
                    ],
                    width="stretch"
                )

            # ---------------------------------
            # CLEANING PREVIEW
            # ---------------------------------

            current_strategy_signature = (
                source_signature,
                tuple(
                    sorted(
                        (str(column_name), strategy)
                        for column_name, strategy in strategies.items()
                    )
                ),
                tuple(
                    (
                        str(column_name),
                        str(dtype)
                    )
                    for column_name, dtype in working_df.dtypes.items()
                )
            )

            if st.button(
                "Preview Final Cleaning",
                type="primary"
            ):

                # Step 1: Handle missing values
                cleaned_df = clean_missing_values(
                    working_df.copy(deep=True),
                    strategies
                )

                # Step 2: Remove duplicates
                final_df = cleaned_df.drop_duplicates().copy()

                # Save results
                st.session_state["cleaned_df"] = cleaned_df

                st.session_state["final_df"] = final_df

                st.session_state["final_preview"] = True

                st.session_state["final_approved"] = False

                st.session_state["preview_signature"] = (
                    current_strategy_signature
                )

            # ---------------------------------
            # FINAL CLEANING PREVIEW
            # ---------------------------------

            preview_is_current = (
                st.session_state.get("final_preview", False)
                and st.session_state.get("preview_signature")
                == current_strategy_signature
            )

            if preview_is_current:

                cleaned_df = st.session_state["cleaned_df"]

                final_df = st.session_state["final_df"]

                duplicates_removed = (
                    len(cleaned_df) - len(final_df)
                )

                st.divider()
                st.header("Final Cleaning Preview")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Original Rows",
                    len(working_df)
                )

                col2.metric(
                    "Duplicates Removed",
                    duplicates_removed
                )

                col3.metric(
                    "Final Rows",
                    len(final_df)
                )

                st.subheader("Original Dataset")

                st.dataframe(
                    original_df,
                    width="stretch"
                )

                st.subheader("Working Dataset")

                st.dataframe(
                    working_df,
                    width="stretch"
                )

                st.subheader("Final Cleaned Dataset")

                st.dataframe(
                    final_df,
                    width="stretch"
                )

                col1, col2 = st.columns(2)

                col1.metric(
                    "Remaining Missing Values",
                    int(final_df.isnull().sum().sum())
                )

                col2.metric(
                    "Remaining Duplicate Rows",
                    int(final_df.duplicated().sum())
                )

                st.write("Cleaning operations completed:")

                st.write("- Approved data type conversions")
                st.write("- Missing-value handling")
                st.write("- Duplicate removal")

                # ---------------------------------
                # FINAL APPROVAL
                # ---------------------------------

                st.divider()

                if not st.session_state.get(
                    "final_approved",
                    False
                ):

                    if st.button("Approve Final Dataset"):

                        st.session_state["final_approved"] = True

                        st.rerun()

                else:

                    st.success(
                        "Final dataset approved successfully!"
                    )

                    st.subheader("Approved Dataset")

                    st.dataframe(
                        final_df,
                        width="stretch"
                    )

                    st.info(
                        "Your cleaned dataset is approved. "
                        "Export options will be added after "
                        "the remaining Milestone 1 tasks."
                    )

            elif st.session_state.get("final_preview", False):

                st.warning(
                    "Your cleaning choices or working data have changed. "
                    "Generate a new preview before approving the dataset."
                )



        # ---------------------------------
        # SQLITE DATABASE INTEGRATION
        # ---------------------------------

        st.divider()
        st.header("SQLite Database Integration")

        st.write(
            "Save your approved cleaned dataset into a local SQLite database."
        )

        if st.session_state.get("final_approved", False):

            table_name = st.text_input(
                "Database Table Name",
                value="cleaned_data"
            )

            if st.button("Save Dataset to SQLite"):

                try:

                    approved_df = st.session_state["final_df"].copy()

                    save_dataframe_to_sqlite(
                        approved_df,
                        table_name
                    )

                    st.success(
                        f"Dataset successfully saved to table '{table_name}'!"
                    )

                    st.session_state["database_saved"] = True

                except Exception as e:

                    st.error(f"Database Error: {e}")

            # Display database tables
            st.subheader("Available Database Tables")

            tables = get_database_tables()

            if not tables.empty:

                st.dataframe(
                    tables,
                    width="stretch"
                )

                selected_table = st.selectbox(
                    "Select a database table",
                    tables["name"].tolist()
                )

                if st.button("Preview Database Table"):

                    table_df = read_table(selected_table)

                    st.subheader("Database Table Preview")

                    st.dataframe(
                        table_df,
                        width="stretch"
                    )

            else:

                st.info("No tables found in the database.")

        else:

            st.info(
                "Approve your final cleaned dataset before saving it to SQLite."
            )



        # ---------------------------------
        # SQL QUERY EXECUTION
        # ---------------------------------

        st.divider()
        st.header("SQL Query Editor")

        st.write(
            "Write SQL queries and execute them directly "
            "on your DataPilot AI database."
        )

        tables = get_database_tables()

        if not tables.empty:

            st.subheader("Available Tables")

            st.dataframe(
                tables,
                width="stretch"
            )

            default_query = "SELECT * FROM cleaned_data LIMIT 10;"

            sql_query = st.text_area(
                "Write your SQL Query",
                value=default_query,
                height=150,
                key="sql_query"
            )

            if st.button("Execute SQL Query", type="primary"):

                try:

                    query_result = execute_sql_query(sql_query)

                    st.session_state["sql_query_result"] = query_result
                    st.session_state["sql_query_used"] = sql_query.strip()

                    st.success("SQL query executed successfully!")

                except Exception as e:

                    st.error(f"SQL Error: {e}")

            if (
    "sql_query_result" in st.session_state
    and st.session_state.get("sql_query_used") == sql_query.strip()
):

                st.subheader("Query Results")

                result = st.session_state["sql_query_result"]

                st.metric("Returned Rows", len(result))

                st.dataframe(
                    result,
                    width="stretch"
                )

        else:

            st.info(
                "Save a dataset to SQLite before executing queries."
            )






        # ---------------------------------
        # BUSINESS KPI DASHBOARD
        # ---------------------------------

        st.divider()
        st.header("Business KPI Dashboard")

        st.write(
            "Automatically calculate important business metrics "
            "from your SQLite database."
        )

        tables = get_database_tables()

        if not tables.empty:

            selected_kpi_table = st.selectbox(
                "Select Dataset for KPI Analysis",
                tables["name"].tolist(),
                key="kpi_table"
            )

            if st.button("Calculate Business KPIs"):
                st.session_state.pop("kpi_results", None)
                st.session_state.pop("kpi_table_used", None)
                try:

                    kpi_df = read_table(selected_kpi_table)

                    kpis = calculate_sales_kpis(kpi_df)

                    st.session_state["kpi_results"] = kpis
                    st.session_state["kpi_table_used"] = selected_kpi_table

                except Exception as e:

                    st.error(f"KPI Calculation Error: {e}")

            if (
    "kpi_results" in st.session_state
    and st.session_state.get("kpi_table_used") == selected_kpi_table
):

                kpis = st.session_state["kpi_results"]

                st.subheader(
                    f"Business Metrics: {st.session_state['kpi_table_used']}"
                )

                # First row of KPIs
                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Total Sales",
                    f"₹{kpis['total_sales']:,.2f}"
                )

                col2.metric(
                    "Total Orders",
                    f"{kpis['total_orders']:,}"
                )

                col3.metric(
                    "Total Quantity Sold",
                    f"{kpis['total_quantity']:,.0f}"
                )

                # Second row of KPIs
                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Average Order Value",
                    f"₹{kpis['average_order_value']:,.2f}"
                )

                col2.metric(
                    "Top Selling Product",
                    kpis["top_product"]
                )

                col3.metric(
                    "Best Sales Region",
                    kpis["best_region"]
                )

                # Product breakdown
                st.subheader("Product Sales Analysis")

                st.dataframe(
                    kpis["product_sales"],
                    width="stretch"
                )

                # Region breakdown
                st.subheader("Regional Sales Analysis")

                st.dataframe(
                    kpis["region_sales"],
                    width="stretch"
                )

        else:

            st.info(
                "Save a dataset to SQLite before calculating KPIs."
            )





        # -----------------------------------------
        # AI VISUALIZATION RECOMMENDATIONS
        # -----------------------------------------

        st.divider()

        st.header("🤖 AI Visualization Assistant")

        st.write(
            "Let DataPilot AI examine your dataset "
            "and recommend useful visualizations automatically."
        )

        if st.button(
            "✨ Generate AI Visualizations",
            type="primary",
            key="generate_ai_visualizations"
        ):

            if st.session_state.get("final_approved", False):
                source_df = st.session_state.get("final_df")

            elif st.session_state.get("type_converted_df") is not None:
                source_df = st.session_state.get("type_converted_df")

            else:
                source_df = st.session_state.get("original_df")

            if source_df is None:
                source_df = st.session_state.get("original_df")

            if source_df is None:

                st.warning("Please upload a dataset first.")

            else:

                try:

                    with st.spinner(
                        "AI is analyzing your dataset and recommending charts..."
                    ):

                        charts = generate_visualizations(
                            source_df.copy(deep=True)
                        )

                        st.session_state["ai_visualization_results"] = charts

                    st.success("AI visualization recommendations generated!")

                except Exception as e:

                    st.error(f"Visualization Error: {e}")


        # -----------------------------------------
        # DISPLAY AI RECOMMENDED CHARTS
        # -----------------------------------------

        if "ai_visualization_results" in st.session_state:

            st.subheader("📊 AI Recommended Visualizations")

            for index, item in enumerate(
                st.session_state["ai_visualization_results"],
                start=1
            ):

                recommendation = item["recommendation"]

                st.markdown(
                    f"### {index}. {recommendation['title']}"
                )

                st.caption(
                    f"Chart Type: {recommendation['chart_type'].title()}"
                )

                st.write(
                    f"**AI Recommendation:** {recommendation['reason']}"
                )

                if "figure" in item:

                    st.plotly_chart(
                        item["figure"],
                        width="stretch",
                        key=f"ai_recommended_chart_{index}"
                    )

                else:

                    st.warning(
                        f"Could not generate this chart: {item['error']}"
                    )








        # =========================================
        # AI DATA ASSISTANT
        # =========================================

        st.header("🤖 AI Data Assistant")

        st.write(
            "Give DataPilot AI a task in simple English. "
            "The Supervisor will select the appropriate agent."
        )

        user_request = st.text_area(
            "What would you like DataPilot AI to do?",
            placeholder="Example: Analyze region-wise sales",
            key="ai_user_request"
        )

        if st.button("Run AI Workflow"):

            if not user_request.strip():
                st.warning("Please enter a task.")
            else:
                try:
                    # Select the best available dataset
                    if st.session_state.get("final_approved", False):
                        source_df = st.session_state["final_df"]

                    elif st.session_state.get("type_converted_df") is not None:
                        source_df = st.session_state["type_converted_df"]

                    else:
                        source_df = st.session_state["original_df"]

                    workflow_input = {
                        "user_request": user_request,
                        "dataframe": source_df.copy(deep=True)
                    }

                    # Run LangGraph workflow
                    with st.spinner("DataPilot AI is working..."):
                        workflow_result = datapilot_workflow.invoke(
                            workflow_input
                        )

                    # Save results so they remain visible after reruns
                    st.session_state["workflow_result"] = workflow_result

                    st.success("AI workflow completed successfully!")

                except Exception as e:
                    st.error(f"AI Workflow Error: {e}")



        # =========================================
        # DISPLAY WORKFLOW RESULTS
        # =========================================

        workflow_result = st.session_state.get("workflow_result")

        if isinstance(workflow_result, dict):

            selected_agent = str(
                workflow_result.get("selected_agent") or ""
            ).strip().lower()

            st.subheader("📊 AI Workflow Results")

            if selected_agent == "sql":

                sql_query = workflow_result.get("sql_query")
                sql_explanation = workflow_result.get("sql_explanation")
                sql_result = workflow_result.get("sql_result")

                if sql_explanation:
                    st.write(sql_explanation)

                if sql_query:
                    st.markdown("**Generated SQL**")
                    st.code(sql_query, language="sql")

                if isinstance(sql_result, pd.DataFrame):
                    if not sql_result.empty:
                        st.markdown("**Query Results**")
                        st.dataframe(sql_result, width="stretch")
                    else:
                        st.info("Query executed, but no rows were returned.")

                elif sql_result is not None:
                    st.write(sql_result)

                else:
                    st.warning("SQL Agent did not return query results.")

        else:
            st.info("Upload a dataset and run an AI workflow to see results.")

            # DEBUG: Show returned keys to help identify missing results
            st.caption(
                f"Returned workflow fields: {', '.join(workflow_result.keys())}"
            )

            # -------------------------------------
            # ANALYTICS AGENT RESULTS
            # -------------------------------------

            
        analytics = workflow_result.get("analytics_result")

        if isinstance(analytics, dict):

            st.subheader("📊 Business Performance")

            # Main dataset metrics
            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total Records", analytics.get("total_rows", 0))
            col2.metric("Columns", analytics.get("total_columns", 0))
            col3.metric("Missing Values", analytics.get("missing_values", 0))
            col4.metric("Duplicate Rows", analytics.get("duplicate_rows", 0))

            # Sales metrics
            sales = analytics.get("sales_kpis")

            if isinstance(sales, dict):

                st.subheader("💰 Sales Performance")

                col1, col2, col3 = st.columns(3)

                col1.metric("Total Sales", f"{sales.get('total_sales', 0):,.2f}")
                col2.metric("Total Orders", f"{sales.get('total_orders', 0):,}")
                col3.metric("Average Order Value", f"{sales.get('average_order_value', 0):,.2f}")

                col1, col2 = st.columns(2)

                col1.metric("Top Product", sales.get("top_product", "N/A"))
                col2.metric("Best Region", sales.get("best_region", "N/A"))

                # Product and region tables
                with st.expander("View Product Performance"):
                    product_sales = sales.get("product_sales")
                    if isinstance(product_sales, pd.DataFrame):
                        st.dataframe(product_sales.head(5), width="stretch")

                with st.expander("View Regional Performance"):
                    region_sales = sales.get("region_sales")
                    if isinstance(region_sales, pd.DataFrame):
                        st.dataframe(region_sales, width="stretch")

            else:
                st.info("Sales-specific metrics are unavailable for this dataset.")

            # AI explanation
            insights = analytics.get("ai_insights")

            st.subheader("🤖 Business Insights")

            if insights:
                st.markdown(insights)
            else:
                st.info("No AI insights were generated.")

            # Technical details hidden by default
            with st.expander("View Technical Analytics"):
                for key in ["column_information", "numeric_summary", "categorical_summary"]:
                    data = analytics.get(key)
                    if isinstance(data, pd.DataFrame):
                        st.subheader(key.replace("_", " ").title())
                        st.dataframe(data, width="stretch")


                # Column information
                column_info = analytics.get("column_information")

                if isinstance(column_info, pd.DataFrame):
                    st.subheader("📋 Column Information")
                    st.dataframe(column_info, width="stretch")

                # Numerical summary
                numeric_summary = analytics.get("numeric_summary")

                if isinstance(numeric_summary, pd.DataFrame):
                    st.subheader("🔢 Numerical Analysis")
                    st.dataframe(numeric_summary, width="stretch")

                # Categorical summary
                categorical_summary = analytics.get("categorical_summary")

                if isinstance(categorical_summary, pd.DataFrame):
                    st.subheader("📊 Categorical Analysis")
                    st.dataframe(categorical_summary, width="stretch")

                # Sales KPIs
                sales = analytics.get("sales_kpis")

                if isinstance(sales, dict):

                    st.divider()
                    st.subheader("💰 Sales Performance")

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Total Sales",
                        f"{sales.get('total_sales', 0):,.2f}"
                    )

                    col2.metric(
                        "Total Orders",
                        f"{sales.get('total_orders', 0):,}"
                    )

                    col3.metric(
                        "Average Order Value",
                        f"{sales.get('average_order_value', 0):,.2f}"
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Total Quantity",
                        f"{sales.get('total_quantity', 0):,.2f}"
                    )

                    col2.metric(
                        "Top Product",
                        str(sales.get("top_product", "N/A"))
                    )

                    col3.metric(
                        "Best Region",
                        str(sales.get("best_region", "N/A"))
                    )

                    product_sales = sales.get("product_sales")

                    if isinstance(product_sales, pd.DataFrame):
                        st.subheader("📦 Product Sales")
                        st.dataframe(product_sales, width="stretch")

                        if not product_sales.empty:
                            product_chart = create_product_sales_chart(
                                product_sales
                            )
                            st.plotly_chart(
                                product_chart,
                                width="stretch"
                            )

                    region_sales = sales.get("region_sales")

                    if isinstance(region_sales, pd.DataFrame):
                        st.subheader("🌍 Regional Sales")

                        st.dataframe(region_sales, width="stretch")

                        if not region_sales.empty:
                            region_chart = create_region_sales_chart(
                                region_sales
                            )
                            st.plotly_chart(
                                region_chart,
                                width="stretch"
                            )

                else:
                    st.info(
                        "The Analytics Agent returned general analytics, "
                        "but no sales-specific KPIs."
                    )

                # AI insights
                insights = analytics.get("ai_insights")

                if insights:
                    st.divider()
                    st.subheader("🤖 AI Data Insights")
                    st.markdown(str(insights))

            # -----------------------------------------
            # SQL AGENT RESULTS
            # -----------------------------------------

            sql_query = workflow_result.get("sql_query")
            sql_explanation = workflow_result.get("sql_explanation")
            sql_result = workflow_result.get("sql_result")

            if selected_agent == "sql":

                st.subheader("🗄️ SQL Analysis")

                if sql_explanation:
                    st.write(sql_explanation)

                if sql_query:
                    st.markdown("**Generated SQL Query**")
                    st.code(sql_query, language="sql")

                if isinstance(sql_result, pd.DataFrame):
                    if not sql_result.empty:
                        st.markdown("**Query Results**")
                        st.dataframe(sql_result, width="stretch")
                    else:
                        st.info("The query executed successfully but returned no rows.")

                elif sql_result is not None:
                    st.write(sql_result)

                else:
                    st.warning("No SQL result was returned by the SQL Agent.")

            # -------------------------------------
            # CLEANING AGENT RESULTS
            # -------------------------------------

            cleaned_dataframe = workflow_result.get("cleaned_dataframe")

            if isinstance(cleaned_dataframe, pd.DataFrame):

                st.divider()
                st.subheader("🧹 Cleaning Agent Results")

                st.write("Cleaned dataset preview:")

                st.dataframe(
                    cleaned_dataframe.head(20),
                    width="stretch"
                )

                st.write("Cleaning Report")

                st.json(
                    workflow_result.get("cleaning_report", {})
                )

            # -------------------------------------
            # FALLBACK / DEBUG INFORMATION
            # -------------------------------------

            has_results = any([
                isinstance(analytics, dict),
                sql_result is not None,
                isinstance(cleaned_dataframe, pd.DataFrame)
            ])

            if not has_results:

                st.warning(
                    "The workflow completed, but no recognized agent result "
                    "was returned to Streamlit."
                )

                st.write("Returned workflow state:")

                st.json({
                    key: str(value)
                    for key, value in workflow_result.items()
                })


                # --------------------------------
                # GENERAL DATASET METRICS
                # --------------------------------

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Total Rows",
                    f"{analytics.get('total_rows', 0):,}"
                )

                col2.metric(
                    "Total Columns",
                    f"{analytics.get('total_columns', 0):,}"
                )

                col3.metric(
                    "Missing Values",
                    f"{analytics.get('missing_values', 0):,}"
                )

                col4.metric(
                    "Duplicate Rows",
                    f"{analytics.get('duplicate_rows', 0):,}"
                )

                st.divider()

                # --------------------------------
                # COLUMN INFORMATION
                # --------------------------------

                st.subheader("📋 Dataset Column Information")

                column_info = analytics.get("column_information")

                if column_info is not None and not column_info.empty:

                    st.dataframe(
                        column_info,
                        width="stretch"
                    )

                # --------------------------------
                # NUMERICAL ANALYSIS
                # --------------------------------

                st.subheader("🔢 Numerical Analysis")

                numeric_summary = analytics.get("numeric_summary")

                if numeric_summary is not None and not numeric_summary.empty:

                    st.dataframe(
                        numeric_summary,
                        width="stretch"
                    )

                else:

                    st.info("No numerical columns found.")

                # --------------------------------
                # CATEGORICAL ANALYSIS
                # --------------------------------

                st.subheader("📊 Categorical Analysis")

                categorical_summary = analytics.get(
                    "categorical_summary"
                )

                if (
                    categorical_summary is not None
                    and not categorical_summary.empty
                ):

                    st.dataframe(
                        categorical_summary,
                        width="stretch"
                    )

                else:

                    st.info("No categorical columns found.")

                # --------------------------------
                # SALES-SPECIFIC ANALYSIS
                # --------------------------------

                if analytics.get("sales_kpis") is not None:

                    st.divider()

                    st.subheader("💰 Specialized Sales Analytics")

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Total Sales",
                        f"{analytics['total_sales']:,.2f}"
                    )

                    col2.metric(
                        "Total Orders",
                        f"{analytics['total_orders']:,}"
                    )

                    col3.metric(
                        "Total Quantity",
                        f"{analytics['total_quantity']:,.2f}"
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Average Order Value",
                        f"{analytics['average_order_value']:,.2f}"
                    )

                    col2.metric(
                        "Top Product",
                        analytics["top_product"]
                    )

                    col3.metric(
                        "Best Region",
                        analytics["best_region"]
                    )

                    # st.subheader("Product Sales")

                    # st.dataframe(
                    #     analytics["product_sales"],
                    #     width="stretch"
                    # )

                    # st.subheader("Regional Sales")

                    # st.dataframe(
                    #     analytics["region_sales"],
                    #     width="stretch"
                    # )

                # --------------------------------
                # AI BUSINESS INSIGHTS
                # --------------------------------

                st.divider()

                st.subheader("🤖 AI Data Insights")

                st.markdown(
                    analytics.get(
                        "ai_insights",
                        "No AI insights available."
                    )
                )
                

                # -----------------------------
                # PRODUCT SALES CHART
                # -----------------------------

                st.subheader("📦 Product Performance")

                product_sales = analytics.get("product_sales")

                if product_sales is not None and not product_sales.empty:

                    product_chart = create_product_sales_chart(
                        product_sales
                    )

                    st.plotly_chart(
                        product_chart,
                        width="stretch"
                    )

                    st.dataframe(
                        product_sales,
                        width="stretch"
                    )

                else:
                    st.info("No product sales data available.")

                st.divider()

                # -----------------------------
                # REGIONAL SALES CHART
                # -----------------------------

                st.subheader("🌍 Regional Performance")

                region_sales = analytics.get("region_sales")

                if region_sales is not None and not region_sales.empty:

                    region_chart = create_region_sales_chart(
                        region_sales
                    )

                    st.plotly_chart(
                        region_chart,
                        width="stretch"
                    )

                    st.dataframe(
                        region_sales,
                        width="stretch"
                    )

                else:
                    st.info("No regional sales data available.")

                st.divider()

                # -----------------------------
                # AI BUSINESS INSIGHTS
                # -----------------------------

                

                st.markdown(
                    analytics.get(
                        "ai_insights",
                        "No AI insights available."
                    )
                )









        # ---------------------------------
        # LOCAL AI MODEL TEST
        # ---------------------------------

        st.divider()
        st.header("Local AI Model - Ollama")

        st.write(
            "Connect DataPilot AI with a locally running language model."
        )

        if st.button("Check Ollama Connection"):

            connected, message = check_ollama_connection()

            if connected:
                st.success(message)
                st.session_state["ollama_connected"] = True

            else:
                st.error(message)
                st.session_state["ollama_connected"] = False


        if st.session_state.get("ollama_connected", False):

            st.success("Qwen 2.5 is ready!")

            user_prompt = st.text_area(
                "Enter your AI prompt",
                value="Explain why data cleaning is important in data analytics.",
                height=120,
                key="ollama_test_prompt"
            )

            if st.button("Generate AI Response"):

                try:

                    with st.spinner("AI is thinking..."):

                        ai_response = generate_ai_response(user_prompt)

                    st.subheader("AI Response")

                    st.write(ai_response)

                except Exception as e:

                    st.error(f"AI Generation Error: {e}")


        # ---------------------------------
        # AI DATA PROFILING
        # ---------------------------------

                
     
        st.divider()
        st.header("🤖 AI Data Profiling")

        st.write(
            "Use your local AI agent to analyze dataset quality "
            "and generate useful observations."
        )

        if st.session_state.get("original_df") is not None:

            if st.button("Generate AI Data Profiling Report"):

                try:
                    dataset = st.session_state["original_df"].copy()

                    with st.spinner("Data Profiling Agent is working..."):

                        ai_report = run_data_profiling_agent(dataset)

                    st.session_state["ai_profiling_report_json"] = ai_report

                    st.success("AI Profiling Report generated successfully!")

                except Exception as e:
                    st.error(f"AI Profiling Error: {e}")

            if "ai_profiling_report_json" in st.session_state:

                report = st.session_state["ai_profiling_report_json"]

                st.subheader("📊 AI Generated Data Profiling Report")

                st.markdown("### 📋 Dataset Summary")
                st.info(report.get("dataset_summary", "Summary unavailable."))

                st.markdown("### ⚠️ Data Quality Issues")

                if report.get("data_quality_issues"):
                    for issue in report["data_quality_issues"]:
                        st.warning(issue)
                else:
                    st.success("No issues identified by AI.")

                st.markdown("### 🧹 Cleaning Recommendations")

                if report.get("cleaning_recommendations"):
                    for recommendation in report["cleaning_recommendations"]:
                        st.write(f"• {recommendation}")
                else:
                    st.info("No recommendations generated.")

                st.markdown("### 📈 Business Analysis Questions")

                if report.get("analysis_questions"):
                    for index, question in enumerate(
                        report["analysis_questions"], start=1
                    ):
                        st.write(f"**{index}.** {question}")
                else:
                    st.info("No analysis questions generated.")

                with st.expander("View Raw JSON Response"):
                    st.json(report)

        else:
            st.info("Upload a dataset to generate an AI profiling report.")



    except Exception as e:
        st.error(
            f"Unable to process the dataset: {e}"
        )
else:
    st.info(
        "Please upload a CSV or Excel file to begin."
    )
