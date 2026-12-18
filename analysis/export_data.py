import os
from analysis.feature_engineering import create_features


def export_clean_data():
    df = create_features()

    if df is None or df.empty:
        print("No data available for export!")
        return

    os.makedirs("data/processed", exist_ok=True)

    export_df = df.drop(columns=["id"], errors="ignore")

    csv_path = "data/processed/fittrack_cleaned_data.csv"
    excel_path = "data/processed/fittrack_cleaned_data.xlsx"

    export_df.to_csv(csv_path, index=False)
    export_df.to_excel(excel_path, index=False)

    print("\n========== DATA EXPORT ==========")
    print("Total Records Exported:", len(export_df))
    print("Total Columns:", len(export_df.columns))
    print("CSV File:", csv_path)
    print("Excel File:", excel_path)
    print("\nCSV AND EXCEL EXPORT COMPLETED!")


if __name__ == "__main__":
    export_clean_data()
