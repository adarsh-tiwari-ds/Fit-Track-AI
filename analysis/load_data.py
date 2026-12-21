import pandas as pd
from database.connection import get_connection


def load_fitness_data(user_id):
    if user_id is None:
        raise ValueError("A valid user_id is required.")

    db = get_connection()

    if db is None:
        return None

    try:
        query = "SELECT * FROM fitness_records WHERE user_id = %s ORDER BY record_date, id"
        df = pd.read_sql(query, db, params=(user_id,))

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
    print("Call load_fitness_data(user_id) with an authenticated user ID.")