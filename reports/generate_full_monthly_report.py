from reports.monthly_report import generate_monthly_report
from reports.monthly_charts import generate_monthly_charts


def generate_full_monthly_report():

    print("\n================================")
    print("  FITTRACK AI MONTHLY GENERATOR")
    print("================================\n")

    print("STEP 1: Generating Monthly Report...")
    generate_monthly_report()

    print("\nSTEP 2: Generating Monthly Charts...")
    generate_monthly_charts()

    print("\n================================")
    print(" MONTHLY REPORT COMPLETED!")
    print("================================")

    print("\nGenerated Files:")
    print("1. reports/monthly_report.txt")
    print("2. reports/monthly_data.csv")
    print("3. reports/charts/monthly_weight.png")
    print("4. reports/charts/monthly_workout.png")
    print("5. reports/charts/monthly_steps.png")
    print("6. reports/charts/monthly_calories.png")


if __name__ == "__main__":
    generate_full_monthly_report()
