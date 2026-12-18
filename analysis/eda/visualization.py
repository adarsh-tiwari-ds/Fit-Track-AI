import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

from analysis.clean_data import clean_fitness_data


def create_visualizations():
    df = clean_fitness_data()

    if df is None or df.empty:
        print("No data available for visualization!")
        return

    sns.set_theme(style="whitegrid")

    # 1. Weight Trend
    plt.figure(figsize=(10, 5))
    sns.lineplot(data=df, x="record_date", y="weight_kg", marker="o")
    plt.title("Weight Trend")
    plt.xlabel("Date")
    plt.ylabel("Weight (kg)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("data/weight_trend.png")
    plt.close()

    # 2. Daily Steps
    plt.figure(figsize=(10, 5))
    sns.barplot(data=df, x="record_date", y="steps")
    plt.title("Daily Steps")
    plt.xlabel("Date")
    plt.ylabel("Steps")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("data/daily_steps.png")
    plt.close()

    # 3. Calories Comparison
    plt.figure(figsize=(10, 5))
    sns.lineplot(data=df, x="record_date", y="calories_consumed",
                 marker="o", label="Consumed")
    sns.lineplot(data=df, x="record_date", y="calories_burned",
                 marker="o", label="Burned")
    plt.title("Calories Consumed vs Burned")
    plt.xlabel("Date")
    plt.ylabel("Calories")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("data/calories_comparison.png")
    plt.close()

    # 4. Sleep Hours
    plt.figure(figsize=(10, 5))
    sns.barplot(data=df, x="record_date", y="sleep_hours")
    plt.title("Daily Sleep Hours")
    plt.xlabel("Date")
    plt.ylabel("Hours")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("data/sleep_hours.png")
    plt.close()

    print("\nAll 4 visualizations created successfully!")


if __name__ == "__main__":
    create_visualizations()