import pandas as pd
from analysis.load_data import load_fitness_data


def clean_fitness_data(user_id):
    if user_id is None:
        raise ValueError("A valid user_id is required.")

    df = load_fitness_data(user_id)

    if df is None:
        return None

    print("\n--- DATA CLEANING STARTED ---")

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nDuplicate Records:")
    print(df.duplicated().sum())

    df = df.drop_duplicates()

    df["record_date"] = pd.to_datetime(df["record_date"])

    numeric_columns = [
        "weight_kg",
        "height_cm",
        "workout_minutes",
        "calories_consumed",
        "calories_burned",
        "sleep_hours",
        "steps"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df = df.dropna(subset=["record_date"])

    print("\nCleaned Dataset:")
    print(df.head())

    print("\nFinal Dataset Shape:")
    print(df.shape)

    return df


if __name__ == "__main__":
    print("Call clean_fitness_data(user_id) with an authenticated user ID.")