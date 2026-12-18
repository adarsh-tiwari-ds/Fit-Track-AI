import os
import pandas as pd


def prepare_ml_dataset():
    file_path = "data/processed/fittrack_cleaned_data.csv"

    if not os.path.exists(file_path):
        print("Cleaned dataset not found!")
        return

    df = pd.read_csv(file_path)

    if len(df) < 5:
        print("Not enough records!")
        return

    print("\n========== FITTRACK AI: ML DATA PREPARATION ==========")

    target = "weight_kg"

    feature_columns = [
        "height_cm",
        "workout_minutes",
        "calories_consumed",
        "calories_burned",
        "sleep_hours",
        "steps"
    ]

    model_df = df[["record_date"] + feature_columns + [target]].dropna()

    # Sort data chronologically
    model_df = model_df.sort_values("record_date").reset_index(drop=True)

    if len(model_df) < 5:
        print("Not enough complete records!")
        return

    X = model_df[feature_columns]
    y = model_df[target]

    # Chronological 75/25 split
    split_index = int(len(model_df) * 0.75)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    os.makedirs("data/ml", exist_ok=True)

    X_train.to_csv("data/ml/X_train.csv", index=False)
    X_test.to_csv("data/ml/X_test.csv", index=False)
    y_train.to_csv("data/ml/y_train.csv", index=False)
    y_test.to_csv("data/ml/y_test.csv", index=False)

    print("\nTraining Records:", len(X_train))
    print("Testing Records:", len(X_test))

    print("\nML datasets saved successfully!")
    print("ML DATA PREPARATION COMPLETED!")


if __name__ == "__main__":
    prepare_ml_dataset()


