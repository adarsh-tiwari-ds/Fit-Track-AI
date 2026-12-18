from connection import get_connection


def create_fitness_table():
    db = get_connection()

    if db is None:
        return

    try:
        cursor = db.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fitness_records (
                id INT AUTO_INCREMENT PRIMARY KEY,
                record_date DATE NOT NULL,
                weight_kg DECIMAL(5,2),
                height_cm DECIMAL(5,2),
                workout_minutes INT,
                calories_consumed INT,
                calories_burned INT,
                sleep_hours DECIMAL(4,2),
                steps INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.commit()
        print("Fitness records table created successfully!")

    except Exception as error:
        print("Error:", error)

    finally:
        db.close()


if __name__ == "__main__":
    create_fitness_table()