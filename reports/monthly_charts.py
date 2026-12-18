import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from database.connection import get_connection


def generate_monthly_charts():

    print("\n================================")
    print("   FITTRACK AI MONTHLY CHARTS")
    print("================================\n")

    db = get_connection()

    if db is None:
        print("Database connection failed!")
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

    df = df[
        (df["record_date"].dt.year == latest_date.year) &
        (df["record_date"].dt.month == latest_date.month)
    ].copy()

    if df.empty:
        print("No records found for this month.")
        return

    # Combine multiple records from the same date
    daily = df.groupby("record_date").agg({
        "weight_kg": "mean",
        "workout_minutes": "sum",
        "steps": "mean",
        "calories_consumed": "sum",
        "calories_burned": "sum"
    }).sort_index()

    output_folder = Path("reports/charts")
    output_folder.mkdir(parents=True, exist_ok=True)

    # 1. Monthly Weight Trend
    plt.figure(figsize=(10, 5))
    plt.plot(daily.index, daily["weight_kg"], marker="o")
    plt.title("Monthly Weight Trend")
    plt.xlabel("Date")
    plt.ylabel("Weight (kg)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_folder / "monthly_weight.png")
    plt.close()

    # 2. Monthly Workout Analysis
    plt.figure(figsize=(10, 5))
    plt.bar(daily.index, daily["workout_minutes"])
    plt.title("Daily Workout Minutes - Monthly")
    plt.xlabel("Date")
    plt.ylabel("Workout Minutes")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_folder / "monthly_workout.png")
    plt.close()

    # 3. Monthly Steps Analysis
    plt.figure(figsize=(10, 5))
    plt.bar(daily.index, daily["steps"])
    plt.title("Daily Steps - Monthly")
    plt.xlabel("Date")
    plt.ylabel("Steps")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_folder / "monthly_steps.png")
    plt.close()

    # 4. Monthly Calories Comparison
    plt.figure(figsize=(10, 5))
    plt.plot(
        daily.index,
        daily["calories_consumed"],
        marker="o",
        label="Calories Consumed"
    )
    plt.plot(
        daily.index,
        daily["calories_burned"],
        marker="o",
        label="Calories Burned"
    )
    plt.title("Monthly Calories Comparison")
    plt.xlabel("Date")
    plt.ylabel("Calories")
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_folder / "monthly_calories.png")
    plt.close()

    print("All 4 monthly charts generated successfully!")
    print("Chart location: reports/charts/")


if __name__ == "__main__":
    generate_monthly_charts()
