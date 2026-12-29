from flask import Flask, jsonify, render_template, request

from records import InvalidRecord, Records


def create_app(store=None):
    app = Flask(__name__)
    records = store if store is not None else Records()

    @app.errorhandler(InvalidRecord)
    def invalid_record(error):
        return jsonify(error=str(error)), error.status

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/students")
    def get_students():
        return jsonify(records.list_all())

    @app.get("/api/students/<roll_number>")
    def get_student(roll_number):
        return jsonify(records.get(roll_number))

    @app.post("/api/students")
    def add_student():
        student = records.add(request.get_json(silent=True))
        return jsonify(message="Student added.", student=student), 201

    @app.put("/api/students/<roll_number>")
    def update_student(roll_number):
        student = records.update(roll_number, request.get_json(silent=True))
        return jsonify(message="Student updated.", student=student)

    @app.delete("/api/students/<roll_number>")
    def delete_student(roll_number):
        records.delete(roll_number, request.args.get("version"))
        return jsonify(message="Student deleted.")

    return app


if __name__ == "__main__":
    create_app().run()
