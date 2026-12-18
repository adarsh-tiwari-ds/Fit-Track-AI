from analysis.clean_data import clean_fitness_data


def create_features():
    df = clean_fitness_data()

    if df is None or df.empty:
        print("No fitness data available!")
        return

    print("\n========== FITTRACK AI: FEATURE ENGINEERING ==========")

    # 1. BMI
    df["bmi"] = (
        df["weight_kg"] /
        ((df["height_cm"] / 100) ** 2)
    ).round(2)

    # 2. Net calorie difference
    df["calorie_difference"] = (
        df["calories_consumed"] - df["calories_burned"]
    )

    # 3. Workout category
    df["workout_category"] = df["workout_minutes"].apply(
        lambda x: "No Workout" if x == 0
        else "Light" if x <= 30
        else "Moderate" if x <= 60
        else "Intense"
    )

    # 4. Sleep category
    df["sleep_category"] = df["sleep_hours"].apply(
        lambda x: "Low" if x < 7
        else "Normal" if x <= 9
        else "High"
    )

    # 5. Activity level
    df["activity_level"] = df["steps"].apply(
        lambda x: "Low" if x < 5000
        else "Moderate" if x < 10000
        else "High"
    )

    print("\nGenerated Features:")
    print(df[[
        "record_date",
        "bmi",
        "calorie_difference",
        "workout_category",
        "sleep_category",
        "activity_level"
    ]].to_string(index=False))

    print("\nNew Dataset Shape:", df.shape)

    print("\nFEATURE ENGINEERING COMPLETED!")

    return df


if __name__ == "__main__":
    create_features()