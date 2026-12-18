import pandas as pd
from database.connection import get_connection


def load_fitness_data():
    db = get_connection()

    if db is None:
        return None

    try:
        query = "SELECT * FROM fitness_records ORDER BY record_date"
        df = pd.read_sql(query, db)

        print("\nFitness Dataset Loaded Successfully!")
        print("\nFirst 5 Records:")
        print(df.head())

        print("\nDataset Shape:")
        print(df.shape)

        return df

    except Exception as error:
        print("Error:", error)
        return None

    finally:
        db.close()


if __name__ == "__main__":
    load_fitness_data()