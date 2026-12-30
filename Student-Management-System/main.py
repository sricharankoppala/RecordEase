"""Terminal interface to the same records used by the Flask dashboard."""
from records import InvalidRecord, Records


FIELDS = ("name", "branch", "year", "cgpa", "email")


def details(student=None):
    changes = {}
    for field in FIELDS:
        previous = f" [{student[field]}]" if student else ""
        value = input(f"{field.upper() if field == 'cgpa' else field.title()}{previous}: ").strip()
        if value or not student:
            changes[field] = value
    return changes


def show(student):
    print(f"{student['roll_number']} | {student['name']} | {student['branch']} | "
          f"Year {student['year']} | CGPA {student['cgpa']} | {student['email']}")


def main():
    records = Records()
    while True:
        print("\nRecordEase\n1. Add student\n2. List students\n3. Search by roll number")
        print("4. Update student\n5. Delete student\n6. Exit")
        choice = input("Choose 1–6: ").strip()
        try:
            if choice == "6":
                break
            if choice == "2":
                students = records.list_all()
                if not students:
                    print("No students yet.")
                for student in students:
                    show(student)
                continue
            if choice not in {"1", "3", "4", "5"}:
                print("Choose a number from 1 to 6.")
                continue
            roll = input("Roll number: ").strip()
            if choice == "1":
                records.add({"roll_number": roll, **details()})
                print("Student added.")
                continue
            student = records.get(roll)
            show(student)
            if choice == "4":
                print("Press Enter to keep a value.")
                changes = details(student)
                if changes:
                    records.update(roll, {**changes, "version": student["version"], "original": student})
                    print("Student updated.")
            if choice == "5" and input("Delete this student? [y/N] ").strip().lower() == "y":
                records.delete(roll, student["version"])
                print("Student deleted.")
        except InvalidRecord as error:
            print(error)


if __name__ == "__main__":
    main()
