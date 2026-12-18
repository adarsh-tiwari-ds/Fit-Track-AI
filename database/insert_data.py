from connection import get_connection


def insert_fitness_record():
    db = get_connection()

    if db is None:
        return

    try:
        cursor = db.cursor()

        query = """
            INSERT INTO fitness_records (
                record_date,
                weight_kg,
                height_cm,
                workout_minutes,
                calories_consumed,
                calories_burned,
                sleep_hours,
                steps
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            "2026-12-17",
            70.0,
            174.0,
            60,
            2200,
            400,
            8.0,
            8500
        )

        cursor.execute(query, values)
        db.commit()

        print("Fitness record inserted successfully!")

    except Exception as error:
        print("Error:", error)

    finally:
        db.close()


if __name__ == "__main__":
    insert_fitness_record()