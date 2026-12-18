from analysis.clean_data import clean_fitness_data


def perform_statistical_analysis():
    df = clean_fitness_data()

    if df is None or df.empty:
        print("No fitness data available!")
        return

    numeric_df = df.select_dtypes(include="number")

    print("\n========== FITTRACK AI: STATISTICAL ANALYSIS ==========")

    # 1. Mean
    print("\n1. MEAN:")
    print(numeric_df.mean().round(2))

    # 2. Median
    print("\n2. MEDIAN:")
    print(numeric_df.median().round(2))

    # 3. Standard Deviation
    print("\n3. STANDARD DEVIATION:")
    print(numeric_df.std().round(2))

    # 4. Minimum Values
    print("\n4. MINIMUM VALUES:")
    print(numeric_df.min())

    # 5. Maximum Values
    print("\n5. MAXIMUM VALUES:")
    print(numeric_df.max())

    # 6. Correlation
    print("\n6. CORRELATION MATRIX:")
    print(numeric_df.corr().round(2))

    print("\n=======================================================")
    print("STATISTICAL ANALYSIS COMPLETED!")


if __name__ == "__main__":
    perform_statistical_analysis()