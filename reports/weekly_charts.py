import os
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from database.connection import get_connection


def generate_weekly_charts():

    db = get_connection()

    if db is None:
        print("Database connection failed.")
        return

    try:
        df = pd.read_sql(
            "SELECT * FROM fitness_records ORDER BY record_date, id",
            db
        )
    finally:
        db.close()

    if df.empty:
        print("No fitness records available.")
        return

    df["record_date"] = pd.to_datetime(df["record_date"])

    latest_date = df["record_date"].max()
    start_date = latest_date - pd.Timedelta(days=6)

    weekly_df = df[
        (df["record_date"] >= start_date) &
        (df["record_date"] <= latest_date)
    ].copy()

    if weekly_df.empty:
        print("No weekly records found.")
        return

    os.makedirs("reports/charts", exist_ok=True)

    weekly_df = weekly_df.sort_values("record_date")

    # 1. Weekly Weight Trend
    plt.figure(figsize=(9, 5))
    plt.plot(
        weekly_df["record_date"],
        weekly_df["weight_kg"],
        marker="o"
    )
    plt.title("Weekly Weight Trend")
    plt.xlabel("Date")
    plt.ylabel("Weight (kg)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("reports/charts/weekly_weight.png")
    plt.close()

    # 2. Weekly Workout Analysis
    plt.figure(figsize=(9, 5))
    plt.bar(
        weekly_df["record_date"].astype(str),
        weekly_df["workout_minutes"]
    )
    plt.title("Weekly Workout Analysis")
    plt.xlabel("Date")
    plt.ylabel("Workout Minutes")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("reports/charts/weekly_workout.png")
    plt.close()

    # 3. Weekly Steps Analysis
    plt.figure(figsize=(9, 5))
    plt.bar(
        weekly_df["record_date"].astype(str),
        weekly_df["steps"]
    )
    plt.title("Weekly Steps Analysis")
    plt.xlabel("Date")
    plt.ylabel("Daily Steps")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("reports/charts/weekly_steps.png")
    plt.close()

    # 4. Weekly Calories Analysis
    plt.figure(figsize=(9, 5))
    plt.plot(
        weekly_df["record_date"],
        weekly_df["calories_consumed"],
        marker="o",
        label="Consumed"
    )
    plt.plot(
        weekly_df["record_date"],
        weekly_df["calories_burned"],
        marker="o",
        label="Burned"
    )
    plt.title("Weekly Calories Analysis")
    plt.xlabel("Date")
    plt.ylabel("Calories")
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("reports/charts/weekly_calories.png")
    plt.close()

    print("All 4 weekly charts generated successfully!")
    print("Chart location: reports/charts/")


if __name__ == "__main__":
    generate_weekly_charts()
