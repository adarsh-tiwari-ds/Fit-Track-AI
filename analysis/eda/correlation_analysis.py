import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

from analysis.clean_data import clean_fitness_data


def perform_correlation_analysis():
    df = clean_fitness_data()

    if df is None or df.empty:
        print("No fitness data available!")
        return

    # Select numeric columns
    numeric_df = df.select_dtypes(include="number")

    # Remove ID column from analysis
    numeric_df = numeric_df.drop(
        columns=["id"], errors="ignore"
    )

    # Calculate correlation
    correlation_matrix = numeric_df.corr()

    print("\n========== CORRELATION ANALYSIS ==========")
    print(correlation_matrix.round(2))

    # Create heatmap
    plt.figure(figsize=(11, 7))

    sns.heatmap(
        correlation_matrix,
        annot=True,
        cmap="coolwarm",
        fmt=".2f",
        linewidths=0.5
    )

    plt.title("FitTrack AI - Fitness Correlation Heatmap")
    plt.tight_layout()

    plt.savefig("data/correlation_heatmap.png")
    plt.close()

    print("\nCorrelation heatmap saved successfully!")
    print("File: data/correlation_heatmap.png")


if __name__ == "__main__":
    perform_correlation_analysis()