# DataPilot AI

## Project documentation, setup guide, features, architecture, and GitHub instructions

**Status:** Paused at a working checkpoint\
**Application:** Local AI-powered data analytics platform\
**Interface:** Streamlit\
**AI runtime:** Ollama (local models; no paid API key required)\
**Orchestration:** LangGraph\
**Data stack:** Python, Pandas, SQLite, Plotly

------------------------------------------------------------------------

## 1. Project overview

DataPilot AI is a local data analytics assistant. Users upload CSV or
Excel datasets, inspect data quality, optionally convert data types and
clean data, save an approved dataset to SQLite, and ask questions in
natural language.

A Supervisor Agent routes requests to specialist agents:

-   **Cleaning Agent:** creates a cleaning preview and report.
-   **SQL Agent:** generates and executes SQLite queries.
-   **Analytics Agent:** calculates general statistics and, when
    compatible fields exist, sales/business KPIs.
-   **Visualization Agent:** recommends charts using the actual dataset
    schema, validates recommendations, and creates Plotly charts.

The application is designed to run locally with Ollama. Python performs
calculations and chart generation; the language model helps interpret
requests, generate SQL, recommend analysis, and explain verified
results.

### Design principles

1.  Local-first AI; no hosted API key is required for the current Ollama
    workflow.
2.  Use Python/Pandas/SQL for numerical correctness.
3.  Use AI for language understanding, recommendations, SQL generation,
    and explanations.
4.  Preview changes before approving them.
5.  Preserve the original uploaded dataset.
6.  Show concise, useful results in Streamlit; keep technical details
    optional.
7.  Keep UI, agents, orchestration, database functions, and data tools
    modular.

------------------------------------------------------------------------

## 2. Technology stack

  Technology       Purpose
  ---------------- --------------------------------------------------
  Python           Main programming language
  Streamlit        Web application interface
  Pandas           Data loading, inspection, cleaning, and analysis
  SQLite           Local database and SQL execution
  Ollama           Runs language models locally
  Qwen 2.5 1.5B    Lightweight development model
  LangGraph        Agent workflow and routing
  Plotly Express   Interactive visualizations

Check the actual `requirements.txt` in the repository for the
authoritative dependency list.

------------------------------------------------------------------------

## 3. Current features

### 3.1 Upload and inspection

-   CSV and Excel upload (`.csv`, `.xlsx`, `.xls`, depending on
    installed Excel engines).
-   Excel sheet selection.
-   Dataset preview.
-   Row and column counts.
-   Column names and detected data types.
-   Missing-value and duplicate-row detection.
-   Numeric and categorical summaries.
-   Dataset-change tracking so session results can be reset when the
    uploaded file or sheet changes.

### 3.2 Data type validation and conversion

-   Inspect detected column types.
-   Preview proposed conversions.
-   Approve or reject conversions.
-   Keep the original uploaded DataFrame separate from the converted
    DataFrame.

### 3.3 Data cleaning

-   Detect missing values and duplicates.
-   Available missing-value strategies include Skip, Mean, Median, Mode,
    and Drop Rows, where applicable.
-   Preview cleaning changes.
-   Approve the cleaned result.
-   Preserve the original upload for comparison and recovery.

The Cleaning Agent should return a proposed DataFrame and report. It
must not silently overwrite the original file or database.

### 3.4 SQLite integration

-   Save the approved dataset to a local SQLite database.
-   List tables and preview table contents.
-   Execute supported SELECT/WITH queries.
-   Display query results in Streamlit.

**Current limitation:** SQL and Analytics workflow nodes use the default
table name `cleaned_data`. Save the approved dataset under this name
before running those agents. Dynamic table selection is a recommended
improvement.

### 3.5 AI Data Assistant and Supervisor

The user enters a natural-language request. The Supervisor routes it to
a specialist agent.

Example requests:

-   Cleaning: "Remove duplicate rows and show missing values."
-   SQL: "Calculate total sales by region."
-   SQL: "Show the top five products by sales."
-   Analytics: "Analyze this dataset and identify important patterns."

The workflow returns structured state fields such as the selected agent,
routing reason, result message, and agent-specific output.

### 3.6 SQL Agent

-   Reads the configured SQLite table.
-   Builds a prompt using the user request and table structure.
-   Uses Ollama to generate SQLite SQL.
-   Parses the model's JSON response.
-   Checks for SELECT/WITH query form and the expected table name.
-   Executes the query.
-   Returns SQL, explanation, result DataFrame, and row count.

**Security note:** A regular-expression check for SELECT/WITH is not a
complete SQL security boundary. Before exposing the application to
untrusted users, use a read-only SQLite connection, robust SQL parsing,
table/column allowlists, query limits, and timeouts.

### 3.7 Analytics Agent

-   Reads the configured SQLite table.
-   Calculates general dataset statistics.
-   Calculates sales KPIs only when compatible sales fields are present.
-   Sends dataset summaries to Ollama for written insights.
-   Returns structured results for Streamlit.

General analytics is intended to work on non-sales datasets.
Sales-specific KPIs are conditional.

### 3.8 Visualization Agent

-   Inspects real column names, data types, unique counts, and sample
    values.
-   Asks Ollama for suitable chart recommendations.
-   Supports bar, line, scatter, pie, and histogram recommendations.
-   Validates chart types, columns, and aggregation options.
-   Uses Plotly/Pandas to create the charts.
-   Returns each chart or its individual error.

The AI recommends what to visualize; Python validates and builds the
actual chart.

------------------------------------------------------------------------

## 4. Architecture

``` text
User
 |
 v
Streamlit application (app.py)
 |
 +--> Upload and dataset selection
 +--> Profiling / type conversion / cleaning preview
 +--> Human approval
 +--> SQLite database (approved dataset)
 |
 +--> AI Data Assistant
        |
        v
   LangGraph workflow
        |
        v
   Supervisor Agent
        |
        +--> Cleaning Agent
        +--> SQL Agent
        +--> Analytics Agent
        +--> Visualization Agent (chart recommendations)
                    |
                    v
              Ollama local model

Pandas --> profiling, validation, cleaning, KPI calculations
SQLite --> persistence and SQL execution
Plotly --> charts
Streamlit --> UI, approvals, and result rendering
```

### Module responsibilities

-   `app.py`: UI, inputs, session state, previews, approvals, and
    rendering.
-   `agents/`: specialist agent logic; agents should return structured
    data and avoid Streamlit UI calls.
-   `orchestration/`: workflow state, Supervisor routing, and LangGraph
    graph.
-   `tools/`: reusable profiling, cleaning, conversion, validation,
    database, SQL, prompt, and Ollama functions.
-   `tests/`: independent agent and workflow tests.
-   `data/`: local database, sample/raw data, processed data, and
    reports.

------------------------------------------------------------------------

## 5. Project structure

This is the structure recorded during development. Compare it with the
actual local folder before publishing; the local checkout may contain
additional or renamed files.

``` text
DataPilot-AI/
├── agents/
│   ├── data_profiling_agent.py
│   ├── supervisor_agent.py
│   ├── cleaning_agent.py
│   ├── sql_agent.py
│   ├── analytics_agent.py
│   ├── visualization_agent.py
│   └── __init__.py
├── dashboard/
├── data/
│   ├── datapilot.db
│   ├── processed/
│   ├── raw/
│   │   └── sample_sales.csv
│   └── reports/
├── models/
├── orchestration/
│   ├── conditional_workflow.py
│   └── first_workflow.py
├── tests/
│   ├── test_data_profiling_agent.py
│   ├── test_supervisor_agent.py
│   ├── test_supervisor_live.py
│   ├── test_sql_agent.py
│   └── test_analytics_agent.py
├── tools/
│   ├── ai_prompts.py
│   ├── analytics_prompts.py
│   ├── database.py
│   ├── data_cleaner.py
│   ├── data_converter.py
│   ├── data_profiler.py
│   ├── data_validator.py
│   ├── duplicate_handler.py
│   ├── error_handler.py
│   ├── kpi_calculator.py
│   ├── ollama_client.py
│   ├── sql_prompts.py
│   └── ...
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

------------------------------------------------------------------------

## 6. Requirements

### Software

-   Windows 10/11, Linux, or macOS.
-   Python 3.10+ recommended; development used Python 3.12.10.
-   Git.
-   VS Code or another Python editor.
-   Ollama installed and running.
-   A model downloaded in Ollama.
-   Project dependencies installed from `requirements.txt`.

### Hardware

There is no universal minimum because model size, quantization, context
length, dataset size, and CPU/GPU acceleration all affect resource use.

Development machine:

-   Intel Core i7-7600U.
-   Approximately 7.87 GB RAM.
-   Intel HD Graphics 620 with limited/shared graphics memory.
-   Qwen 2.5 1.5B through Ollama.

A small model is more practical on this machine. Larger models may be
slow or may not fit in available memory.

------------------------------------------------------------------------

## 7. Installation and running

### Step 1 --- Clone the repository

``` powershell
git clone https://github.com/YOUR-USERNAME/DataPilot-AI.git
cd DataPilot-AI
```

### Step 2 --- Create and activate a virtual environment

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, call the environment's Python directly:

``` powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Step 3 --- Install dependencies

``` powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If a required imported package is missing from `requirements.txt`, add
it to the file and reinstall. Do not depend on packages that happen to
be installed globally on one computer.

### Step 4 --- Install Ollama and download the development model

Install Ollama from:

https://ollama.com/

Then:

``` powershell
ollama --version
ollama pull qwen2.5:1.5b
ollama list
```

If Ollama is not already running as a background service:

``` powershell
ollama serve
```

Keep Ollama running while using DataPilot AI.

### Step 5 --- Check model configuration

Open:

``` text
tools/ollama_client.py
```

Ensure the configured model name matches a model shown by `ollama list`.
The development model is `qwen2.5:1.5b`; the exact variable and call
signature depend on the current file.

### Step 6 --- Start Streamlit

From the project root:

``` powershell
python -m streamlit run app.py
```

Open the local URL shown in the terminal, normally:

``` text
http://localhost:8501
```

Stop the app with `Ctrl + C`.

------------------------------------------------------------------------

## 8. How to use the application

### Step 1 --- Upload data

1.  Open DataPilot AI in the browser.
2.  Upload a CSV or Excel file.
3.  Select the required Excel sheet if applicable.
4.  Inspect the data preview.

Use a copy of important data while testing.

### Step 2 --- Inspect data quality

Review row/column counts, column names, data types, missing values,
duplicates, and numeric/categorical summaries.

### Step 3 --- Review type conversions

Inspect each proposed conversion and its preview. Approve only when the
resulting values are correct.

### Step 4 --- Clean the dataset

1.  Choose a missing-value strategy where applicable.
2.  Review duplicate handling.
3.  Preview the proposed cleaned dataset.
4.  Compare it with the original.
5.  Approve the cleaned dataset only when satisfied.

### Step 5 --- Save to SQLite

Save the approved dataset using the current default table name:

``` text
cleaned_data
```

The SQL and Analytics agents cannot use the expected table if it has not
been saved.

### Step 6 --- Ask the AI Data Assistant

Example SQL requests:

-   `Calculate total sales by region.`
-   `Show the top 10 products by sales.`
-   `Count records in each category.`

Example cleaning requests:

-   `Identify missing values in the dataset.`
-   `Remove duplicate rows and show me a preview.`

Example analytics requests:

-   `Analyze this dataset and summarize its important characteristics.`
-   `Identify columns with the highest number of unique values.`

Review which agent the Supervisor selected and inspect the returned
result.

### Step 7 --- Review results and charts

Read the key findings first. Expand technical sections for SQL, full
tables, and column-level information. Check results before using them to
make decisions.

------------------------------------------------------------------------

## 9. Can users with more powerful hardware change the model?

**Yes.** DataPilot AI is not permanently tied to Qwen 2.5 1.5B. A user
can download another Ollama model and configure the application to use
it.

For example:

``` powershell
ollama pull qwen2.5:3b
ollama list
```

Then change the configured model name in `tools/ollama_client.py` to the
exact installed tag and restart Streamlit. Check the selected model's
published requirements before downloading it.

### What affects model choice?

  -----------------------------------------------------------------------
  Resource                            Effect
  ----------------------------------- -----------------------------------
  System RAM                          Supports CPU inference and model
                                      memory

  GPU VRAM                            Holds model layers when GPU
                                      acceleration is used

  GPU capability                      Affects speed and supported
                                      acceleration

  Model size                          Larger models generally need more
                                      memory

  Quantization                        Can reduce memory use, with
                                      possible quality trade-offs

  Context length                      Longer prompts and schemas consume
                                      more memory

  CPU                                 Important when inference runs
                                      partly or fully on CPU
  -----------------------------------------------------------------------

More RAM alone does not guarantee GPU acceleration. GPU compatibility,
VRAM, drivers, and Ollama support matter too. Ollama can also run on
CPU, although it may be slower.

### Recommended improvement: configurable model name

Instead of editing source code every time, make the model configurable
through an environment variable. Example:

``` python
import os

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b"
)
```

Pass `OLLAMA_MODEL` to the Ollama call in `ollama_client.py`.

PowerShell example:

``` powershell
$env:OLLAMA_MODEL = "qwen2.5:3b"
python -m streamlit run app.py
```

This is a recommended improvement, not a claim that the current project
already supports this environment variable. Adapt it to the existing
Ollama client function.

------------------------------------------------------------------------

## 10. Current limitations

1.  SQL and Analytics currently use the `cleaned_data` table name.
2.  Sales KPIs require compatible sales-related fields; other datasets
    should use general analytics.
3.  Supervisor routing depends on its prompt and local model quality.
4.  Generated SQL can be incorrect and must be validated.
5.  SELECT/WITH prefix checks alone do not provide complete SQL
    security.
6.  AI chart recommendations must be validated against actual DataFrame
    columns and types.
7.  Large files may be limited by local memory and processing time.
8.  AI-generated insights should explain calculated results, not be
    treated as the source of numerical truth.
9.  Small local models may produce weaker SQL and less detailed
    explanations than larger models.
10. Local execution reduces reliance on hosted AI services, but users
    should still review local software, logs, configuration, and any
    external integrations.

------------------------------------------------------------------------

## 11. Recommended future improvements

These are proposed improvements, not features to claim as completed
until implemented and tested.

### Priority 1 --- Dataset independence

-   Pass the selected SQLite table name through workflow state.
-   Remove hardcoded `cleaned_data` references.
-   Pass the active DataFrame or schema to agents.
-   Validate requested columns.
-   Explain clearly when a requested calculation is not possible.

### Priority 2 --- Question-aware analytics

-   Pass the user's exact question to Analytics Agent.
-   Identify metric, grouping column, filters, and time column from the
    schema.
-   Calculate results with Pandas or SQL.
-   Ask Ollama to explain verified results.
-   Never let the model invent figures.

### Priority 3 --- More precise cleaning requests

-   Support requests targeting specific columns.
-   Show exactly which rows and columns will change.
-   Include before/after counts in reports.
-   Keep preview, approval, and saving separate.
-   Allow users to reject changes.

### Priority 4 --- Safer and clearer SQL

-   Use a read-only SQLite connection.
-   Parse and validate SQL structurally.
-   Restrict accessible tables and columns.
-   Add query timeouts and result limits.
-   Display SQL, explanation, row count, and result table.
-   Explain empty results clearly.

### Priority 5 --- Better Supervisor routing

-   Handle mixed requests by asking a clarifying question or running a
    controlled sequence.
-   Add examples for cleaning, SQL, analytics, and visualization.
-   Display routing reasons.
-   Test ambiguous requests.

### Priority 6 --- Better visualizations

-   Detect date, categorical, numeric, and identifier columns.
-   Avoid using ID columns as meaningful measures.
-   Validate aggregations and missing values.
-   Provide sensible fallback charts.
-   Allow manual chart and column selection.

### Priority 7 --- Better end-user experience

-   Keep terminal output minimal.
-   Show important KPIs and actionable findings first.
-   Put SQL and technical tables in expanders.
-   Add exports for cleaned data, query results, and reports.
-   Improve loading, empty-state, and error messages.

### Priority 8 --- Testing

-   Test non-sales datasets.
-   Test dates, nulls, mixed types, and unusual column names.
-   Test malformed Ollama JSON.
-   Test invalid SQL and empty query results.
-   Test different dataset sizes and local models.
-   Add regression tests for fixed bugs.

### Priority 9 --- Packaging

-   Add README screenshots.
-   Include a small synthetic sample dataset.
-   Document model download and hardware guidance.
-   Consider Docker or an installer later.
-   Add versioned configuration and structured logging.

------------------------------------------------------------------------

## 12. Testing checklist

### Upload and profiling

-   [ ] Upload CSV.
-   [ ] Upload Excel.
-   [ ] Select different Excel sheets.
-   [ ] Test missing values and duplicate rows.
-   [ ] Test dates and mixed data types.
-   [ ] Test unusual column names.
-   [ ] Change the uploaded file and verify old session results reset.

### Cleaning

-   [ ] Test mean, median, and mode where applicable.
-   [ ] Test dropping rows.
-   [ ] Test duplicate detection.
-   [ ] Review preview before approval.
-   [ ] Verify original data remains unchanged.
-   [ ] Verify approved data is saved correctly.

### SQLite and SQL

-   [ ] Save approved data as `cleaned_data`.
-   [ ] List and preview the table.
-   [ ] Run a simple SELECT query.
-   [ ] Run a GROUP BY query.
-   [ ] Test a query returning no rows.
-   [ ] Test invalid SQL.
-   [ ] Verify query and results appear in Streamlit.
-   [ ] Verify writes and multiple statements are rejected.

### Analytics and visualization

-   [ ] Test a sales dataset and a non-sales dataset.
-   [ ] Verify calculations against manual calculations.
-   [ ] Verify insights do not invent figures.
-   [ ] Test chart recommendations with different column types.
-   [ ] Test invalid model-generated columns.
-   [ ] Verify chart errors do not stop other UI sections.

### Local AI

-   [ ] Verify Ollama is running.
-   [ ] Verify the configured model is installed.
-   [ ] Test empty and malformed model responses.
-   [ ] Test another model after changing configuration.

------------------------------------------------------------------------

## 13. GitHub preparation

Before pushing, inspect `.gitignore`. Do not upload virtual
environments, secrets, local databases, private datasets, caches, or
generated files.

Suggested `.gitignore`:

``` gitignore
# Python
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/

# Virtual environments
.venv/
venv/
env/

# Secrets
.env
.env.*
!.env.example
.streamlit/secrets.toml

# Local databases
*.db
*.sqlite
*.sqlite3

# User data and generated outputs
data/raw/*
data/processed/*
data/reports/*
!data/raw/.gitkeep
!data/processed/.gitkeep
!data/reports/.gitkeep

# Model files
models/*
*.pkl
*.joblib
*.onnx
*.gguf

# Editors and OS
.vscode/
.idea/
.DS_Store
Thumbs.db
```

If you want to publish a sample dataset, use a small synthetic dataset
in a clearly named sample-data folder. Do not publish real customer or
personal data.

Check tracked files:

``` powershell
git ls-files
```

If a database is already tracked, `.gitignore` alone will not untrack
it. To keep it locally but remove it from the next commit:

``` powershell
git rm --cached data/datapilot.db
```

Use the correct path for any other tracked private file. Removing a file
from the latest commit does not erase it from Git history; if a secret
was committed, rotate it and follow GitHub's history-removal guidance.

### First push

1.  Create an empty GitHub repository named `DataPilot-AI`. If the local
    project already has a README, avoid initializing the remote with
    another README to prevent an unnecessary history conflict.
2.  Run these commands from the project root:

``` powershell
git init
git add .
git status
```

Inspect `git status` carefully. Ensure `.venv`, `.env`, databases,
private datasets, and generated files are not staged.

Then:

``` powershell
git commit -m "Initial release of DataPilot AI"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/DataPilot-AI.git
git push -u origin main
```

Replace the URL with the actual repository URL.

### Future updates

``` powershell
git status
git add .
git status
git commit -m "Describe the changes"
git push
```

Example commit messages:

``` powershell
git commit -m "Improve SQL agent result handling"
git commit -m "Add dataset-aware visualization validation"
git commit -m "Improve Streamlit analytics results"
```

If `origin` already exists:

``` powershell
git remote -v
git remote set-url origin https://github.com/YOUR-USERNAME/DataPilot-AI.git
```

------------------------------------------------------------------------

## 14. Suggested GitHub repository description

> DataPilot AI is a local AI-powered data analytics assistant built with
> Python, Streamlit, Pandas, SQLite, LangGraph, Plotly, and Ollama.
> Upload CSV/Excel datasets, inspect data quality, preview cleaning
> operations, run natural-language SQL queries, generate analytics, and
> create visualizations using local AI models.

Suggested repository topics:

``` text
python
streamlit
data-analytics
pandas
sqlite
ollama
langgraph
plotly
llm
multi-agent
```

------------------------------------------------------------------------

## 15. Suggested portfolio description

**DataPilot AI --- Local AI-Powered Data Analytics Platform**

Built a local-first data analytics application that lets users upload
CSV and Excel files, inspect data quality, preview cleaning operations,
save approved datasets to SQLite, and interact with data using
natural-language requests.

Implemented a Supervisor-based multi-agent workflow using LangGraph,
with specialist agents for cleaning, SQL generation/execution,
analytics, and visualization recommendations. Integrated Ollama to run
language models locally, while using Pandas and Plotly for deterministic
calculations and chart generation.

**Technologies:** Python, Streamlit, Pandas, SQLite, LangGraph, Ollama,
Plotly.

Only list features as completed on a résumé if they are implemented and
tested in the published version.

------------------------------------------------------------------------

## 16. Project checkpoint and pause status

At the pause point:

-   The Streamlit application runs locally.
-   CSV/Excel upload and data processing features have been developed.
-   Cleaning, SQLite, SQL, analytics, and visualization modules are
    present.
-   LangGraph Supervisor routing is implemented.
-   Ollama is used for local model responses.
-   SQL workflow results have been connected to Streamlit.
-   SQL response parsing was hardened against non-dictionary JSON
    responses.
-   Workflow node output was simplified to structured return values.
-   The user confirmed that the project is working at this checkpoint.

Before publishing, run the app from a clean virtual environment and
verify the actual files, dependencies, and `.gitignore`.

**Recommended next development task:** make the active SQLite table
configurable, then test the complete workflow on a non-sales dataset.
This is a key step toward genuine dataset independence.

------------------------------------------------------------------------

## 17. Quick command reference

``` powershell
# Activate environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Check local models
ollama list

# Download development model
ollama pull qwen2.5:1.5b

# Run Streamlit
python -m streamlit run app.py

# Example tests (use only modules present in your checkout)
python -m tests.test_analytics_agent
python -m tests.test_sql_agent
python -m tests.test_supervisor_agent

# Git
git status
git add .
git commit -m "Describe changes"
git push
```

For a test module that does not exist in the local checkout, use the
actual available test filename.
