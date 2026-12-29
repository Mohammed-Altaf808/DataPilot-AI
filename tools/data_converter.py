
import pandas as pd


def convert_column(df, column, target_type):

    converted_df = df.copy()

    original_values = converted_df[column].copy()

    # Convert to numeric
    if target_type == "Numeric":

        converted_values = pd.to_numeric(
            original_values,
            errors="coerce"
        )

    # Convert to datetime
    elif target_type == "Datetime":

        converted_values = pd.to_datetime(
            original_values,
            errors="coerce",
            format="mixed"
        )

    # Convert to text
    elif target_type == "Text":

        converted_values = original_values.astype("string")

    else:
        raise ValueError("Unsupported data type")

    # Identify invalid values
    invalid_mask = (
        original_values.notna()
        & converted_values.isna()
    )

    # Create error report
    error_report = pd.DataFrame({
        "Row Index": original_values.index[invalid_mask],
        "Column": column,
        "Original Value": original_values[invalid_mask].values,
        "Expected Type": target_type
    })

    # Apply conversion to the copied dataset
    converted_df[column] = converted_values

    return converted_df, error_report
