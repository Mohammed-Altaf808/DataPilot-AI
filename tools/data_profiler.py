
import pandas as pd


def profile_dataframe(df):

    # 1. Basic dataset information
    total_rows = df.shape[0]
    total_columns = df.shape[1]
    total_cells = df.size

    # 2. Missing value analysis
    missing_values = df.isnull().sum()

    if total_rows > 0:
        missing_percentage = (
            missing_values / total_rows
        ) * 100
    else:
        missing_percentage = missing_values.astype(float)

    total_missing = int(missing_values.sum())

    # 3. Duplicate analysis
    duplicate_rows = int(df.duplicated().sum())

    # 4. Unique value analysis
    unique_values = df.nunique()

    # 5. Column-level report
    column_profile = pd.DataFrame({
        "Column": df.columns,
        "Data Type": df.dtypes.astype(str).values,
        "Missing Values": missing_values.values,
        "Missing Percentage": missing_percentage.round(2).values,
        "Unique Values": unique_values.values
    })

    # 6. Dataset completeness
    if total_cells > 0:
        completeness = (
            (total_cells - total_missing) / total_cells
        ) * 100
    else:
        completeness = 100.0

    # 7. Return all results
    return {
        "total_rows": total_rows,
        "total_columns": total_columns,
        "total_missing": total_missing,
        "duplicate_rows": duplicate_rows,
        "completeness": round(completeness, 2),
        "column_profile": column_profile
    }
