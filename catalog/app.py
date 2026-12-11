
from flask import Flask, jsonify, request
from database import get_connection, init_db
from threading import Lock
from uuid import uuid4
import requests
import os
import math

app = Flask(__name__)

init_db()

# Replica configuration
ROLE = os.getenv("CATALOG_ROLE", "primary")

PRIMARY_URL = "http://catalog:5001"
REPLICA_URL = "http://catalog2:5001"
FRONTEND_URL = "http://frontend:5000"

# Serialize write operations
write_lock = Lock()

# Stop further writes after an uncertain failure
blocked_books = set()


@app.route("/search/<topic>", methods=["GET"])
def search(topic):
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT id, title
            FROM books
            WHERE LOWER(topic) = LOWER(?)
            """,
            (topic,)
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    finally:
        conn.close()


@app.route("/info/<int:item_id>", methods=["GET"])
def info(item_id):
    conn = get_connection()

    try:
        row = conn.execute(
            """
            SELECT title, price, quantity
            FROM books
            WHERE id = ?
            """,
            (item_id,)
        ).fetchone()

        if row is None:
            return jsonify({
                "error": "Book not found"
            }), 404

        return jsonify(dict(row))

    finally:
        conn.close()


# Forward writes from the secondary to the primary
def forward_write(method, path, data=None):
    try:
        response = requests.request(
            method,
            f"{PRIMARY_URL}{path}",
            json=data,
            timeout=25
        )

        return jsonify(
            response.json()
        ), response.status_code

    except requests.exceptions.RequestException:
        return jsonify({
            "error": "Primary catalog unavailable"
        }), 503


# Internal server-to-server request
def internal_post(url, data):
    response = requests.post(
        url,
        json=data,
        timeout=5
    )

    response.raise_for_status()

    return response.json()


# Internal endpoint for database synchronization
@app.route(
    "/internal/sync/<int:item_id>",
    methods=["POST"]
)
def synchronize_book(item_id):

    if ROLE != "replica":
        return jsonify({
            "error": "Replica endpoint only"
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid synchronization data"
        }), 400

    price = data.get("price")
    quantity = data.get("quantity")

    if (
        type(price) not in (int, float)
        or not math.isfinite(price)
        or price < 0
        or type(quantity) is not int
        or quantity < 0
    ):
        return jsonify({
            "error": "Invalid book values"
        }), 400

    with write_lock:
        conn = get_connection()

        try:
            conn.execute("BEGIN IMMEDIATE")

            cursor = conn.execute(
                """
                UPDATE books
                SET price = ?, quantity = ?
                WHERE id = ?
                """,
                (price, quantity, item_id)
            )

            if cursor.rowcount == 0:
                conn.rollback()

                return jsonify({
                    "error": "Book not found"
                }), 404

            conn.commit()

            print(
                f"REPLICA SYNC: Book {item_id}, "
                f"price={price}, quantity={quantity}",
                flush=True
            )

            return jsonify({
                "message": "Replica synchronized",
                "book_id": item_id
            })

        finally:
            conn.close()


# Common write operation for update and purchase
def write_book(item_id, changes, decrement=False):

    with write_lock:

        if item_id in blocked_books:
            return jsonify({
                "error": "Book requires synchronization recovery"
            }), 503

        conn = get_connection()

        try:
            row = conn.execute(
                """
                SELECT id, title, price, quantity
                FROM books
                WHERE id = ?
                """,
                (item_id,)
            ).fetchone()

            if row is None:
                return jsonify({
                    "error": "Book not found"
                }), 404

            price = changes.get("price", row["price"])

            quantity = changes.get(
                "quantity", row["quantity"]
            )

            if decrement:

                if row["quantity"] <= 0:
                    return jsonify({
                        "error": "Book out of stock"
                    }), 400

                quantity = row["quantity"] - 1

            token = str(uuid4())

            try:
                # Step 1: Invalidate cache BEFORE writing
                internal_post(
                    f"{FRONTEND_URL}/cache/invalidate/{item_id}",
                    {"token": token}
                )

                print(
                    f"INVALIDATION ACK: Book {item_id}",
                    flush=True
                )

                # Step 2: Prepare primary database update
                conn.execute("BEGIN IMMEDIATE")

                conn.execute(
                    """
                    UPDATE books
                    SET price = ?, quantity = ?
                    WHERE id = ?
                    """,
                    (price, quantity, item_id)
                )

                # Step 3: Synchronize the replica
                internal_post(
                    f"{REPLICA_URL}/internal/sync/{item_id}",
                    {
                        "price": price,
                        "quantity": quantity
                    }
                )

                # Step 4: Commit primary database
                conn.commit()

                print(
                    f"PRIMARY SYNC COMPLETE: Book {item_id}, "
                    f"price={price}, quantity={quantity}",
                    flush=True
                )

                # Step 5: Allow frontend reads again
                internal_post(
                    f"{FRONTEND_URL}/cache/complete/{item_id}",
                    {"token": token}
                )

            except (
                requests.exceptions.RequestException,
                Exception
            ) as error:

                conn.rollback()
                blocked_books.add(item_id)

                print(
                    f"WRITE FAILED: Book {item_id}: {error}",
                    flush=True
                )

                return jsonify({
                    "error": "Update failed or synchronization uncertain"
                }), 503

            if decrement:
                return jsonify({
                    "title": row["title"],
                    "remaining_quantity": quantity
                }), 200

            return jsonify({
                "message": "Book updated successfully",
                "book": {
                    "id": item_id,
                    "title": row["title"],
                    "price": price,
                    "quantity": quantity
                }
            }), 200

        finally:
            conn.close()


@app.route("/update/<int:item_id>", methods=["PUT"])
def update(item_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Invalid update data"
        }), 400

    if set(data) - {"price", "quantity"}:
        return jsonify({
            "error": "Only price and quantity can be updated"
        }), 400

    if "price" in data:
        price = data["price"]

        if (
            type(price) not in (int, float)
            or not math.isfinite(price)
            or price < 0
        ):
            return jsonify({
                "error": "Invalid price"
            }), 400

    if "quantity" in data:
        quantity = data["quantity"]

        if type(quantity) is not int or quantity < 0:
            return jsonify({
                "error": "Invalid quantity"
            }), 400

    if ROLE == "replica":
        return forward_write(
            "PUT",
            f"/update/{item_id}",
            data
        )

    return write_book(item_id, data)


@app.route("/decrement/<int:item_id>", methods=["POST"])
def decrement(item_id):

    if ROLE == "replica":
        return forward_write(
            "POST",
            f"/decrement/{item_id}"
        )

    return write_book(
        item_id,
        {},
        decrement=True
    )


if __name__ == "__main__":
    print(
        f"Catalog role: {ROLE}",
        flush=True
    )

    app.run(
        host="0.0.0.0",
        port=5001,
        debug=False,
        threaded=True
    )
