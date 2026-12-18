import os
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

from analysis.feature_engineering import create_features


def generate_eda_report():
    df = create_features()

    if df is None or df.empty:
        print("No data available for EDA!")
        return

    os.makedirs("data/eda_reports", exist_ok=True)

    sns.set_theme(style="whitegrid")

    print("\n========== FITTRACK AI: EDA REPORT ==========")

    # 1. Dataset Overview
    print("\n1. DATASET OVERVIEW")
    print("Rows:", df.shape[0])
    print("Columns:", df.shape[1])
    print("\nData Types:")
    print(df.dtypes)

    # 2. Statistical Summary
    print("\n2. STATISTICAL SUMMARY")
    print(df.describe().round(2))

    # 3. Missing Values
    print("\n3. MISSING VALUES")
    print(df.isnull().sum())

    # 4. Weight Distribution
    plt.figure(figsize=(8, 5))
    sns.histplot(data=df, x="weight_kg", kde=True)
    plt.title("Weight Distribution")
    plt.tight_layout()
    plt.savefig("data/eda_reports/weight_distribution.png")
    plt.close()

    # 5. Steps Distribution
    plt.figure(figsize=(8, 5))
    sns.histplot(data=df, x="steps", kde=True)
    plt.title("Daily Steps Distribution")
    plt.tight_layout()
    plt.savefig("data/eda_reports/steps_distribution.png")
    plt.close()

    # 6. Sleep Distribution
    plt.figure(figsize=(8, 5))
    sns.histplot(data=df, x="sleep_hours", kde=True)
    plt.title("Sleep Hours Distribution")
    plt.tight_layout()
    plt.savefig("data/eda_reports/sleep_distribution.png")
    plt.close()

    # 7. Workout Distribution
    plt.figure(figsize=(8, 5))
    sns.countplot(data=df, x="workout_category")
    plt.title("Workout Category Distribution")
    plt.tight_layout()
    plt.savefig("data/eda_reports/workout_distribution.png")
    plt.close()

    print("\nEDA charts saved in data/eda_reports/")
    print("\nEDA REPORT COMPLETED!")


if __name__ == "__main__":
    generate_eda_report()