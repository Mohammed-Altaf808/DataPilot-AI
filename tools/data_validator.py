
import pandas as pd
from pandas.api.types import is_string_dtype


def validate_data_types(df):

    results = []

    for column in df.columns:

        current_type = str(df[column].dtype)
        suggested_type = current_type

        # Check text columns, including object and string dtypes
        if is_string_dtype(df[column].dtype):

            non_null_values = df[column].dropna()

            if len(non_null_values) > 0:

                # Check numeric conversion
                numeric_values = pd.to_numeric(
                    non_null_values,
                    errors="coerce"
                )

                numeric_valid = numeric_values.notna().all()

                # Check date conversion
                date_values = pd.to_datetime(
                    non_null_values,
                    errors="coerce",
                    format="mixed"
                )

                date_valid = date_values.notna().all()

                # Suggest a type only when conversion is possible
                if date_valid:
                    suggested_type = "Datetime"

                elif numeric_valid:
                    suggested_type = "Numeric"

        results.append({
            "Column": column,
            "Current Type": current_type,
            "Suggested Type": suggested_type,
            "Needs Conversion": suggested_type != current_type
        })

    return pd.DataFrame(results)
