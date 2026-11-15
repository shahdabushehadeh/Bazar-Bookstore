from flask import Flask, jsonify
import requests
import sqlite3
import os

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "orders.db")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,
            book_id INTEGER,
            book_title TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):
    try:
        response = requests.post(
            f"http://catalog:5001/decrement/{item_id}",
            timeout=10
        )
    except requests.exceptions.RequestException:
        return jsonify({"error": "Catalog server unavailable"}), 503

    if response.status_code in (400, 404):
        return jsonify(response.json()), response.status_code

    if response.status_code != 200:
        return jsonify({"error": "Catalog update failed"}), 500

    book_data = response.json()
    title = book_data["title"]
    remaining_quantity = book_data["remaining_quantity"]

    try:
        conn = sqlite3.connect(DB_PATH, timeout=10)
        try:
            conn.execute(
                "INSERT INTO orders (book_id, book_title) VALUES (?, ?)",
                (item_id, title)
            )
            conn.commit()
        finally:
            conn.close()
    except sqlite3.Error:
        app.logger.exception("Order logging failed")
        return jsonify({
            "error": "Stock decremented but order logging failed"
        }), 500

    print(f"bought book {title}", flush=True)

    return jsonify({
        "message": "Purchase successful",
        "book": title,
        "remaining_quantity": remaining_quantity
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=True)