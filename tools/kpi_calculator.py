
import pandas as pd


def normalize_columns(df):

    data = df.copy()

    data.columns = [
        str(column)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
        for column in data.columns
    ]

    return data


def calculate_general_kpis(df):

    if df is None or df.empty:
        raise ValueError("Dataset is empty.")

    data = normalize_columns(df)

    numeric_columns = data.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = data.select_dtypes(
        include=["object", "category", "bool"]
    ).columns.tolist()

    total_rows = len(data)

    column_information = pd.DataFrame([
        {
            "column": column,
            "data_type": str(data[column].dtype),
            "missing_values": int(data[column].isnull().sum()),
            "unique_values": int(data[column].nunique())
        }
        for column in data.columns
    ])

    # Only calculate statistics for numeric columns.
    if numeric_columns:

        numeric_summary = (
            data[numeric_columns]
            .describe()
            .round(2)
            .reset_index()
            .rename(columns={"index": "statistic"})
        )

    else:
        numeric_summary = pd.DataFrame()

    categorical_summary = []

    for column in categorical_columns:

        counts = data[column].value_counts().head(5)

        categorical_summary.append({
            "column": column,
            "unique_values": int(data[column].nunique()),
            "most_common_value": (
                str(counts.index[0])
                if not counts.empty else "N/A"
            ),
            "most_common_count": (
                int(counts.iloc[0])
                if not counts.empty else 0
            )
        })

    return {
        "total_rows": total_rows,
        "total_columns": len(data.columns),
        "missing_values": int(data.isnull().sum().sum()),
        "duplicate_rows": int(data.duplicated().sum()),
        "column_information": column_information,
        "numeric_summary": numeric_summary,
        "categorical_summary": pd.DataFrame(
            categorical_summary
        ),
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns
    }


def calculate_sales_kpis(df):

    if df is None or df.empty:
        raise ValueError("Dataset is empty.")

    data = normalize_columns(df)

    # Identify supported column names.
    aliases = {
        "order_id": ["order_id"],
        "quantity": ["quantity", "qty"],
        "sales": ["sales", "revenue", "total_sales"],
        "product": ["product", "product_name"],
        "region": ["region"]
    }

    resolved = {}

    for key, possible_names in aliases.items():

        resolved[key] = next(
            (
                name for name in possible_names
                if name in data.columns
            ),
            None
        )

    # Sales analytics requires these columns.
    required = [
        "order_id",
        "quantity",
        "sales",
        "product",
        "region"
    ]

    missing = [
        name for name in required
        if resolved[name] is None
    ]

    if missing:
        raise ValueError(
            f"Sales analytics requires these fields: {missing}"
        )

    order = resolved["order_id"]
    quantity = resolved["quantity"]
    sales = resolved["sales"]
    product = resolved["product"]
    region = resolved["region"]

    data[quantity] = pd.to_numeric(
        data[quantity], errors="coerce"
    )

    data[sales] = pd.to_numeric(
        data[sales], errors="coerce"
    )

    valid = data.dropna(
        subset=[quantity, sales, product, region]
    ).copy()

    if valid.empty:
        raise ValueError("No valid sales records found.")

    total_sales = valid[sales].sum()
    total_orders = data[order].nunique()
    total_quantity = valid[quantity].sum()

    average_order_value = (
        total_sales / total_orders
        if total_orders else 0
    )

    product_sales = (
        valid.groupby(product)[sales]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
        .rename(columns={product: "product",
                         sales: "total_sales"})
    )

    region_sales = (
        valid.groupby(region)[sales]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
        .rename(columns={region: "region",
                         sales: "total_sales"})
    )

    return {
        "total_sales": round(float(total_sales), 2),
        "total_orders": int(total_orders),
        "total_quantity": round(float(total_quantity), 2),
        "average_order_value": round(
            float(average_order_value), 2
        ),
        "top_product": str(product_sales.iloc[0]["product"]),
        "best_region": str(region_sales.iloc[0]["region"]),
        "product_sales": product_sales,
        "region_sales": region_sales
    }
