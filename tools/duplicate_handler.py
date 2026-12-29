
import pandas as pd


def detect_duplicates(df):
    duplicate_rows = df[df.duplicated(keep=False)]

    return {
        "duplicate_count": int(df.duplicated().sum()),
        "duplicate_data": duplicate_rows
    }


def remove_duplicates(df):
    cleaned_df = df.copy()

    cleaned_df = cleaned_df.drop_duplicates()

    return cleaned_df
