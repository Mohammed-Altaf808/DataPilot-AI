
import pandas as pd


def generate_error_report(df):
    """
    Detect data quality issues and return
    a centralized error report.
    """

    errors = []

    def add_error(index, column, issue, value, action):
        errors.append({
            "Row Index": index,
            "Column": column,
            "Issue": issue,
            "Current Value": value,
            "Suggested Action": action
        })

    # 1. Detect missing values
    for column in df.columns:
        missing_rows = df[df[column].isna()]

        for index in missing_rows.index:
            add_error(
                index,
                column,
                "Missing Value",
                None,
                "Fill or remove the value"
            )

    # 2. Detect duplicate rows
    duplicate_rows = df[df.duplicated(keep=False)]

    for index in duplicate_rows.index:
        add_error(
            index,
            "Multiple Columns",
            "Duplicate Row",
            "Duplicate record",
            "Review and remove duplicate"
        )

    # 3. Detect empty text values
    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:
        empty_mask = (
            df[column]
            .astype("string")
            .str.strip()
            .eq("")
            .fillna(False)
        )

        for index in df.index[empty_mask]:
            add_error(
                index,
                column,
                "Empty Text",
                "",
                "Provide a valid value"
            )

    # 4. Detect likely invalid numeric values
    numeric_keywords = (
        "quantity", "price", "salary", "amount",
        "age", "count", "revenue", "sales",
        "total", "bonus", "marks"
    )

    for column in df.columns:

        if pd.api.types.is_numeric_dtype(df[column]):
            continue

        values = df[column].dropna()

        if values.empty:
            continue

        numeric_values = pd.to_numeric(
            values,
            errors="coerce"
        )

        valid_count = numeric_values.notna().sum()
        valid_ratio = valid_count / len(values)

        column_name = str(column).lower()

        likely_numeric = (
            valid_ratio >= 0.5
            or any(word in column_name for word in numeric_keywords)
        )

        if likely_numeric:
            invalid_values = numeric_values[numeric_values.isna()]

            for index in invalid_values.index:
                add_error(
                    index,
                    column,
                    "Invalid Numeric Value",
                    values.loc[index],
                    "Correct the value or convert the column"
                )

    # 5. Detect likely invalid date values
    date_keywords = (
        "date", "time", "dob",
        "timestamp", "created_at",
        "updated_at"
    )

    for column in df.columns:

        if pd.api.types.is_datetime64_any_dtype(df[column]):
            continue

        values = df[column].dropna()

        if values.empty:
            continue

        date_values = pd.to_datetime(
            values,
            errors="coerce",
            format="mixed"
        )

        valid_count = date_values.notna().sum()
        valid_ratio = valid_count / len(values)

        column_name = str(column).lower()

        likely_date = (
            valid_ratio >= 0.5
            or any(word in column_name for word in date_keywords)
        )

        if likely_date:
            invalid_values = date_values[date_values.isna()]

            for index in invalid_values.index:
                add_error(
                    index,
                    column,
                    "Invalid Date Value",
                    values.loc[index],
                    "Correct the date format"
                )

    # 6. Return centralized error report
    columns = [
        "Row Index",
        "Column",
        "Issue",
        "Current Value",
        "Suggested Action"
    ]

    return pd.DataFrame(errors, columns=columns)
