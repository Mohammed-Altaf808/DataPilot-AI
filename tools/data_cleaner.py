
import pandas as pd


def clean_missing_values(df, strategies):

    # Preserve original dataset
    cleaned_df = df.copy()

    for column, strategy in strategies.items():

        if cleaned_df[column].isnull().sum() == 0:
            continue

        if strategy == "mean":
            if pd.api.types.is_numeric_dtype(cleaned_df[column]):
                value = cleaned_df[column].mean()
                cleaned_df[column] = cleaned_df[column].fillna(value)

        elif strategy == "median":
            if pd.api.types.is_numeric_dtype(cleaned_df[column]):
                value = cleaned_df[column].median()
                cleaned_df[column] = cleaned_df[column].fillna(value)

        elif strategy == "mode":
            if not cleaned_df[column].mode().empty:
                value = cleaned_df[column].mode().iloc[0]
                cleaned_df[column] = cleaned_df[column].fillna(value)

        elif strategy == "drop":
            cleaned_df = cleaned_df.dropna(subset=[column])

    return cleaned_df
