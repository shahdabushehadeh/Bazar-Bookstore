from flask import Flask, jsonify, request
from database import get_connection, init_db

app = Flask(__name__)

# Initialize database
init_db()


@app.route("/search/<topic>", methods=["GET"])
def search(topic):
    connection = get_connection()

    rows = connection.execute(
        "SELECT id, title FROM books WHERE LOWER(topic) = LOWER(?)",
        (topic,)
    ).fetchall()

    connection.close()

    return jsonify([
        {"id": row["id"], "title": row["title"]}
        for row in rows
    ])


@app.route("/info/<int:item_id>", methods=["GET"])
def info(item_id):
    connection = get_connection()

    row = connection.execute(
        "SELECT * FROM books WHERE id = ?",
        (item_id,)
    ).fetchone()

    connection.close()

    if row is None:
        return jsonify({"error": "Book not found"}), 404

    return jsonify({
        "title": row["title"],
        "price": row["price"],
        "quantity": row["quantity"]
    })


@app.route("/update/<int:item_id>", methods=["PUT"])
def update(item_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    if not data or not set(data).issubset({"price", "quantity"}):
        return jsonify({"error": "Provide price or quantity"}), 400

    if "price" in data:
        if type(data["price"]) not in (int, float) or data["price"] < 0:
            return jsonify({"error": "Invalid price"}), 400

    if "quantity" in data:
        if type(data["quantity"]) is not int or data["quantity"] < 0:
            return jsonify({"error": "Invalid quantity"}), 400

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        row = connection.execute(
            "SELECT * FROM books WHERE id = ?",
            (item_id,)
        ).fetchone()

        if row is None:
            connection.rollback()
            return jsonify({"error": "Book not found"}), 404

        new_price = data.get("price", row["price"])
        new_quantity = data.get("quantity", row["quantity"])

        connection.execute(
            "UPDATE books SET price = ?, quantity = ? WHERE id = ?",
            (new_price, new_quantity, item_id)
        )

        connection.commit()

        return jsonify({
            "message": "Book updated successfully",
            "book": {
                "id": item_id,
                "title": row["title"],
                "price": new_price,
                "quantity": new_quantity
            }
        })

    finally:
        connection.close()


# Atomic stock decrement for concurrent purchases
@app.route("/decrement/<int:item_id>", methods=["POST"])
def decrement(item_id):
    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        row = connection.execute(
            "SELECT title, quantity FROM books WHERE id = ?",
            (item_id,)
        ).fetchone()

        if row is None:
            connection.rollback()
            return jsonify({"error": "Book not found"}), 404

        if row["quantity"] <= 0:
            connection.rollback()
            return jsonify({"error": "Book out of stock"}), 400

        new_quantity = row["quantity"] - 1

        connection.execute(
            "UPDATE books SET quantity = ? WHERE id = ?",
            (new_quantity, item_id)
        )

        connection.commit()

        return jsonify({
            "title": row["title"],
            "remaining_quantity": new_quantity
        }), 200

    finally:
        connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)