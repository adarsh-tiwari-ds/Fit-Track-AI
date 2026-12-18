from analysis.clean_data import clean_fitness_data


def perform_basic_analysis():
    df = clean_fitness_data()

    if df is None or df.empty:
        print("No fitness data available!")
        return

    print("\n========== FITTRACK AI: BASIC ANALYSIS ==========")

    print("\n1. Average Weight:")
    print(df["weight_kg"].mean(), "kg")

    print("\n2. Average Daily Steps:")
    print(df["steps"].mean())

    print("\n3. Average Calories Consumed:")
    print(df["calories_consumed"].mean())

    print("\n4. Average Calories Burned:")
    print(df["calories_burned"].mean())

    print("\n5. Average Sleep:")
    print(df["sleep_hours"].mean(), "hours")

    print("\n6. Average Workout Duration:")
    print(df["workout_minutes"].mean(), "minutes")

    print("\n=================================================")


if __name__ == "__main__":
    perform_basic_analysis()