from analysis.clean_data import clean_fitness_data


def check_data_quality():
    df = clean_fitness_data()

    if df is None or df.empty:
        print("No data available!")
        return

    print("\n========== FITTRACK AI: DATA QUALITY REPORT ==========")

    print("\n1. Dataset Information:")
    print("Total Rows:", df.shape[0])
    print("Total Columns:", df.shape[1])

    print("\n2. Missing Values:")
    print(df.isnull().sum())

    print("\n3. Duplicate Records:")
    print("Total Duplicates:", df.duplicated().sum())

    print("\n4. Invalid Fitness Values:")

    checks = {
        "weight_kg": df["weight_kg"] <= 0,
        "height_cm": df["height_cm"] <= 0,
        "workout_minutes": df["workout_minutes"] < 0,
        "calories_consumed": df["calories_consumed"] < 0,
        "calories_burned": df["calories_burned"] < 0,
        "sleep_hours": df["sleep_hours"] < 0,
        "steps": df["steps"] < 0
    }

    for column, condition in checks.items():
        print(column, ":", condition.sum(), "invalid values")

    print("\n5. Column Data Types:")
    print(df.dtypes)

    print("\n6. Dataset Growth Analysis:")
    total_records = len(df)
    print("Current Records:", total_records)
    print("Target Records:", 100)
    print("Records Needed:", max(0, 100 - total_records))

    if total_records < 30:
        print("Dataset Status: Very Small")
        print("Recommendation: Collect more real fitness records.")
    elif total_records < 100:
        print("Dataset Status: Growing")
        print("Recommendation: Continue collecting records.")
    else:
        print("Dataset Status: Good Starting Size")
        print("Recommendation: Continue monitoring data quality.")

    print("\n======================================================")
    print("DATA QUALITY CHECK COMPLETED!")


if __name__ == "__main__":
    check_data_quality()
