
from flask import Flask, jsonify, request
import requests
import sqlite3
import os
from threading import Lock
from uuid import uuid4

app = Flask(__name__)

DB_PATH = os.path.join(
    os.path.dirname(__file__), "orders.db"
)

ROLE = os.getenv("ORDER_ROLE", "primary")

PRIMARY_URL = "http://order:5002"
REPLICA_URL = "http://order2:5002"
CATALOG_URL = "http://catalog:5001"

purchase_lock = Lock()


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                book_id INTEGER,
                book_title TEXT,
                order_uuid TEXT
            )
        """)

        # Support databases created in Lab 1
        columns = conn.execute(
            "PRAGMA table_info(orders)"
        ).fetchall()

        if "order_uuid" not in [
            column["name"] for column in columns
        ]:
            conn.execute(
                "ALTER TABLE orders ADD COLUMN order_uuid TEXT"
            )

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_order_uuid ON orders(order_uuid)
        """)

        conn.commit()

    finally:
        conn.close()


init_db()


def save_order(order_uuid, book_id, title):
    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO orders
            (order_uuid, book_id, book_title)
            VALUES (?, ?, ?)
            ON CONFLICT(order_uuid) DO NOTHING
        """, (order_uuid, book_id, title))

        conn.commit()

    finally:
        conn.close()


# Internal endpoint for order replication
@app.route("/internal/sync", methods=["POST"])
def sync_order():

    if ROLE != "replica":
        return jsonify({
            "error": "Replica endpoint only"
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid order data"
        }), 400

    order_uuid = data.get("order_uuid")
    book_id = data.get("book_id")
    title = data.get("book_title")

    if (
        not isinstance(order_uuid, str)
        or not order_uuid
        or type(book_id) is not int
        or book_id <= 0
        or not isinstance(title, str)
        or not title
    ):
        return jsonify({
            "error": "Invalid order values"
        }), 400

    try:
        save_order(order_uuid, book_id, title)

        print(
            f"ORDER REPLICA SYNC: {order_uuid}",
            flush=True
        )

        return jsonify({
            "message": "Order synchronized",
            "order_uuid": order_uuid
        }), 200

    except sqlite3.Error:
        app.logger.exception("Replica logging failed")

        return jsonify({
            "error": "Replica logging failed"
        }), 500


# Display orders for consistency testing
@app.route("/orders", methods=["GET"])
def get_orders():
    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT id, order_uuid, book_id, book_title
            FROM orders
            ORDER BY id
        """).fetchall()

        return jsonify([dict(row) for row in rows])

    finally:
        conn.close()


# Purchase endpoint
@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):

    # Forward purchases to the primary order server
    if ROLE == "replica":
        try:
            response = requests.post(
                f"{PRIMARY_URL}/purchase/{item_id}",
                timeout=25
            )

            return jsonify(
                response.json()
            ), response.status_code

        except requests.exceptions.RequestException:
            return jsonify({
                "error": "Primary order server unavailable"
            }), 503

    # Serialize purchases on the primary server
    with purchase_lock:

        try:
            response = requests.post(
                f"{CATALOG_URL}/decrement/{item_id}",
                timeout=18
            )

        except requests.exceptions.RequestException:
            return jsonify({
                "error": "Catalog unavailable or purchase outcome uncertain"
            }), 503

        if response.status_code in (400, 404):
            return jsonify(
                response.json()
            ), response.status_code

        if response.status_code != 200:
            return jsonify({
                "error": "Catalog update failed"
            }), 503

        book_data = response.json()

        title = book_data["title"]
        remaining_quantity = book_data["remaining_quantity"]

        # Unique identifier shared by both replicas
        order_uuid = str(uuid4())

        order_data = {
            "order_uuid": order_uuid,
            "book_id": item_id,
            "book_title": title
        }

        try:
            # Save the order on the primary
            save_order(order_uuid, item_id, title)

            # Replicate the order to the secondary
            sync_response = requests.post(
                f"{REPLICA_URL}/internal/sync",
                json=order_data,
                timeout=5
            )

            sync_response.raise_for_status()

        except (
            sqlite3.Error,
            requests.exceptions.RequestException
        ):
            app.logger.exception(
                "Order synchronization failed"
            )

            return jsonify({
                "error": "Stock decremented but order synchronization failed",
                "order_uuid": order_uuid
            }), 503

        print(
            f"ORDER SYNC COMPLETE: {order_uuid}",
            flush=True
        )

        print(f"bought book {title}", flush=True)

        return jsonify({
            "message": "Purchase successful",
            "order_uuid": order_uuid,
            "book": title,
            "remaining_quantity": remaining_quantity
        }), 200


if __name__ == "__main__":

    print(f"Order role: {ROLE}", flush=True)

    app.run(
        host="0.0.0.0",
        port=5002,
        debug=False,
        threaded=True
    )
