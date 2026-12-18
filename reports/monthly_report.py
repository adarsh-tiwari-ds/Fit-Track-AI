import pandas as pd
from pathlib import Path
from database.connection import get_connection


def generate_monthly_report():

    print("\n================================")
    print("     FITTRACK AI MONTHLY REPORT")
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

    monthly_data = df[
        (df["record_date"].dt.year == latest_date.year) &
        (df["record_date"].dt.month == latest_date.month)
    ].copy()

    if monthly_data.empty:
        print("No records found for this month.")
        return

    avg_weight = monthly_data["weight_kg"].mean()
    avg_steps = monthly_data["steps"].mean()
    avg_sleep = monthly_data["sleep_hours"].mean()

    total_workout = monthly_data["workout_minutes"].sum()
    total_calories_consumed = monthly_data["calories_consumed"].sum()
    total_calories_burned = monthly_data["calories_burned"].sum()

    month_name = latest_date.strftime("%B %Y")

    report = f"""
========================================
       FITTRACK AI MONTHLY REPORT
========================================

Report Month: {month_name}

Total Records: {len(monthly_data)}

AVERAGE WEIGHT: {avg_weight:.2f} kg

TOTAL WORKOUT: {total_workout} minutes

AVERAGE STEPS PER RECORD: {avg_steps:.0f}

AVERAGE SLEEP: {avg_sleep:.2f} hours

TOTAL CALORIES CONSUMED: {total_calories_consumed}

TOTAL CALORIES BURNED: {total_calories_burned}

========================================
             END OF REPORT
========================================
"""

    print(report)

    output_folder = Path("reports")
    output_folder.mkdir(exist_ok=True)

    report_path = output_folder / "monthly_report.txt"
    csv_path = output_folder / "monthly_data.csv"

    report_path.write_text(report, encoding="utf-8")
    monthly_data.to_csv(csv_path, index=False)

    print("Monthly report saved successfully!")
    print("Files:")
    print(report_path)
    print(csv_path)


if __name__ == "__main__":
    generate_monthly_report()
