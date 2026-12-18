from connection import get_connection
from datetime import datetime


def add_daily_record():
    print("\n===== FITTRACK AI - DAILY FITNESS ENTRY =====")

    # 1. Get daily fitness details
    try:
        record_date = input("Date (YYYY-MM-DD): ").strip()
        datetime.strptime(record_date, "%Y-%m-%d")

        weight = float(input("Weight (kg): "))
        height = float(input("Height (cm): "))
        workout = int(input("Workout minutes: "))
        consumed = int(input("Calories consumed: "))
        burned = int(input("Calories burned: "))
        sleep = float(input("Sleep hours: "))
        steps = int(input("Daily steps: "))

        # 2. Validate entered values
        if weight <= 0 or height <= 0:
            print("Weight and height must be greater than zero!")
            return

        if workout < 0 or consumed < 0 or burned < 0:
            print("Values cannot be negative!")
            return

        if sleep < 0 or steps < 0:
            print("Sleep and steps cannot be negative!")
            return

    except ValueError:
        print("Invalid input! Please check date and numeric values.")
        return

    # 3. Connect to MySQL
    db = get_connection()

    if db is None:
        return

    try:
        cursor = db.cursor()

        # 4. Check whether this date already exists
        check_query = """
            SELECT id
            FROM fitness_records
            WHERE record_date = %s
            ORDER BY id DESC
            LIMIT 1
        """

        cursor.execute(check_query, (record_date,))
        existing_record = cursor.fetchone()

        # 5. Prepare fitness values
        values = (
            weight,
            height,
            workout,
            consumed,
            burned,
            sleep,
            steps
        )

        if existing_record:
            # Update existing record
            update_query = """
                UPDATE fitness_records
                SET weight_kg = %s,
                    height_cm = %s,
                    workout_minutes = %s,
                    calories_consumed = %s,
                    calories_burned = %s,
                    sleep_hours = %s,
                    steps = %s
                WHERE id = %s
            """

            cursor.execute(
                update_query,
                values + (existing_record[0],)
            )

            print("\nExisting daily record updated successfully!")

        else:
            # Insert new record
            insert_query = """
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

            cursor.execute(
                insert_query,
                (record_date,) + values
            )

            print("\nNew daily record inserted successfully!")

        # 6. Save changes
        db.commit()
        print("FitTrack AI database updated!")

    except Exception as error:
        db.rollback()
        print("\nDatabase Error:", error)

    finally:
        db.close()
        print("Database connection closed!")


if __name__ == "__main__":
    add_daily_record()