from reports.weekly_report import generate_weekly_report
from reports.weekly_charts import generate_weekly_charts


def generate_full_report():

    print("\n================================")
    print("   FITTRACK AI REPORT GENERATOR")
    print("================================\n")

    print("STEP 1: Generating Weekly Report...")
    generate_weekly_report()

    print("\nSTEP 2: Generating Weekly Charts...")
    generate_weekly_charts()

    print("\n================================")
    print(" COMPLETE WEEKLY REPORT GENERATED")
    print("================================")

    print("\nGenerated Files:")
    print("1. reports/weekly_report.txt")
    print("2. reports/weekly_data.csv")
    print("3. reports/charts/weekly_weight.png")
    print("4. reports/charts/weekly_workout.png")
    print("5. reports/charts/weekly_steps.png")
    print("6. reports/charts/weekly_calories.png")


if __name__ == "__main__":
    generate_full_report()
