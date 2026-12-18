import os
import pandas as pd
from database.connection import get_connection


def generate_weekly_report():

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
        print("No records found for this week.")
        return

    os.makedirs("reports", exist_ok=True)

    average_weight = round(weekly_df["weight_kg"].mean(), 2)
    total_workout = int(weekly_df["workout_minutes"].sum())
    average_steps = round(weekly_df["steps"].mean())
    average_sleep = round(weekly_df["sleep_hours"].mean(), 2)
    total_consumed = int(weekly_df["calories_consumed"].sum())
    total_burned = int(weekly_df["calories_burned"].sum())

    report = f"""
========================================
       FITTRACK AI WEEKLY REPORT
========================================

Report Period:
{start_date.date()} to {latest_date.date()}

Total Records: {len(weekly_df)}

AVERAGE WEIGHT: {average_weight} kg

TOTAL WORKOUT: {total_workout} minutes

AVERAGE DAILY STEPS: {average_steps}

AVERAGE SLEEP: {average_sleep} hours

TOTAL CALORIES CONSUMED: {total_consumed}

TOTAL CALORIES BURNED: {total_burned}

========================================
           END OF REPORT
========================================
"""

    print(report)

    with open(
        "reports/weekly_report.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(report)

    weekly_df.to_csv(
        "reports/weekly_data.csv",
        index=False
    )

    print("Weekly report saved successfully!")
    print("Files: reports/weekly_report.txt")
    print("       reports/weekly_data.csv")


if __name__ == "__main__":
    generate_weekly_report()
