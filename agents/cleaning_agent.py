
from tools.data_cleaner import clean_missing_values
from tools.duplicate_handler import (
    detect_duplicates,
    remove_duplicates
)
from tools.data_validator import validate_data_types


def run_cleaning_agent(df):

    if df is None:
        raise ValueError("No dataset provided to Cleaning Agent.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    # Preserve original dataset
    original_df = df.copy(deep=True)

    original_rows = len(original_df)
    original_columns = len(original_df.columns)

    # Step 1: Count missing values
    missing_before = int(original_df.isnull().sum().sum())

    missing_rows_before = int(
        original_df.isnull().any(axis=1).sum()
    )

    # Step 2: Remove rows containing missing values
    strategies = {
        column: "drop"
        for column in original_df.columns
    }

    cleaned_df = clean_missing_values(
        original_df,
        strategies
    )

    rows_after_missing = len(cleaned_df)

    # Step 3: Detect duplicates
    duplicate_info = detect_duplicates(cleaned_df)

    duplicates_before = duplicate_info["duplicate_count"]

    # Step 4: Remove duplicates
    cleaned_df = remove_duplicates(cleaned_df)

    rows_after_cleaning = len(cleaned_df)

    # Step 5: Validate data types
    validation_report = validate_data_types(cleaned_df)

    missing_after = int(cleaned_df.isnull().sum().sum())

    duplicates_after = int(cleaned_df.duplicated().sum())

    # Step 6: Generate report
    cleaning_report = {
        "original_rows": original_rows,
        "original_columns": original_columns,
        "missing_values_before": missing_before,
        "missing_rows_removed": original_rows - rows_after_missing,
        "duplicates_removed": duplicates_before,
        "final_rows": rows_after_cleaning,
        "final_columns": len(cleaned_df.columns),
        "missing_values_after": missing_after,
        "duplicates_after": duplicates_after,
        "validation_report": validation_report
    }

    return {
        "cleaned_df": cleaned_df,
        "cleaning_report": cleaning_report
    }
