
from flask import Flask, jsonify
import requests
from threading import Lock

app = Flask(__name__)

# Catalog server replicas
CATALOG_SERVERS = [
    "http://catalog:5001",
    "http://catalog2:5001"
]

# Order server replicas
ORDER_SERVERS = [
    "http://order:5002",
    "http://order2:5002"
]

catalog_index = 0
catalog_lock = Lock()


# Round Robin load balancing
def get_catalog_server():
    global catalog_index

    with catalog_lock:
        server = CATALOG_SERVERS[catalog_index]

        catalog_index = (
            catalog_index + 1
        ) % len(CATALOG_SERVERS)

    return server


# Forward catalog requests
def catalog_request(path):
    server = get_catalog_server()

    print(
        f"Request forwarded to: {server}",
        flush=True
    )

    try:
        response = requests.get(
            f"{server}{path}",
            timeout=10
        )

        return jsonify(response.json()), response.status_code

    except requests.exceptions.RequestException:
        return jsonify({
            "error": "Catalog server unavailable"
        }), 503


@app.route("/search/<topic>", methods=["GET"])
def search(topic):
    return catalog_request(f"/search/{topic}")


@app.route("/info/<int:item_id>", methods=["GET"])
def info(item_id):
    return catalog_request(f"/info/{item_id}")


@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):

    # Use the first order server until replication
    # and database synchronization are implemented.
    server = ORDER_SERVERS[0]

    try:
        response = requests.post(
            f"{server}/purchase/{item_id}",
            timeout=30
        )

        return jsonify(response.json()), response.status_code

    except requests.exceptions.RequestException:
        return jsonify({
            "error": "Order server unavailable"
        }), 503


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
