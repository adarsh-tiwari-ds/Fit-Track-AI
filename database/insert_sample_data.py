from connection import get_connection


def insert_sample_data():
    db = get_connection()

    if db is None:
        return

    try:
        cursor = db.cursor()

        query = """
            INSERT INTO fitness_records (
                record_date, weight_kg, height_cm,
                workout_minutes, calories_consumed,
                calories_burned, sleep_hours, steps
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        records = [
            ("2026-12-11", 70.5, 174, 45, 2100, 300, 7.5, 7500),
            ("2026-12-12", 70.3, 174, 60, 2200, 400, 8.0, 9000),
            ("2026-12-13", 70.2, 174, 50, 2000, 350, 7.0, 8000),
            ("2026-12-14", 70.0, 174, 70, 2300, 450, 8.5, 10500),
            ("2026-12-15", 70.1, 174, 40, 2150, 280, 7.5, 7000),
            ("2026-12-16", 69.9, 174, 65, 2250, 420, 8.0, 9500),
            ("2026-12-17", 69.8, 174, 55, 2100, 380, 7.5, 8500)
        ]

        cursor.executemany(query, records)
        db.commit()

        print(f"{cursor.rowcount} fitness records inserted successfully!")

    except Exception as error:
        print("Error:", error)

    finally:
        db.close()


if __name__ == "__main__":
    insert_sample_data()