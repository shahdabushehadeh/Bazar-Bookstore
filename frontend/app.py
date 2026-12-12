
from flask import Flask, jsonify, request
import requests
from threading import Lock
from collections import OrderedDict
from urllib.parse import quote

app = Flask(__name__)

CATALOG_SERVERS = [
    "http://catalog:5001",
    "http://catalog2:5001"
]

ORDER_SERVERS = [
    "http://order:5002",
    "http://order2:5002"
]

# Catalog Round Robin
catalog_index = 0
catalog_lock = Lock()

# Order Round Robin
order_index = 0
order_lock = Lock()

# In-memory LRU cache
cache = OrderedDict()
cache_lock = Lock()
CACHE_LIMIT = 100

cache_hits = 0
cache_misses = 0
cache_invalidations = 0

# Track books currently being updated
updating_books = {}

# Prevent old responses from entering the cache
book_versions = {}
cache_epoch = 0


def get_catalog_server():
    global catalog_index

    with catalog_lock:
        server = CATALOG_SERVERS[catalog_index]

        catalog_index = (
            catalog_index + 1
        ) % len(CATALOG_SERVERS)

    return server


# Round Robin for Order servers
def get_order_server():
    global order_index

    with order_lock:
        server = ORDER_SERVERS[order_index]

        order_index = (
            order_index + 1
        ) % len(ORDER_SERVERS)

    return server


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

        return response.json(), response.status_code

    except requests.exceptions.RequestException:
        return {
            "error": "Catalog server unavailable"
        }, 503


@app.route("/search/<topic>", methods=["GET"])
def search(topic):
    data, status = catalog_request(
        f"/search/{quote(topic, safe='')}"
    )

    return jsonify(data), status


@app.route("/info/<int:item_id>", methods=["GET"])
def info(item_id):
    global cache_hits, cache_misses

    use_cache = request.args.get("cache", "1") != "0"

    with cache_lock:

        # Do not return data during an update
        if item_id in updating_books:
            return jsonify({
                "error": "Book update in progress"
            }), 503

        version = book_versions.get(item_id, 0)
        epoch = cache_epoch

        if use_cache and item_id in cache:
            cache_hits += 1
            cache.move_to_end(item_id)

            print(
                f"CACHE HIT: Book {item_id}",
                flush=True
            )

            return jsonify(cache[item_id]), 200, {
                "X-Cache": "HIT"
            }

        if use_cache:
            cache_misses += 1

    cache_status = "MISS" if use_cache else "BYPASS"

    print(
        f"CACHE {cache_status}: Book {item_id}",
        flush=True
    )

    data, status = catalog_request(
        f"/info/{item_id}"
    )

    with cache_lock:

        # Reject responses affected by concurrent writes
        if (
            item_id in updating_books
            or book_versions.get(item_id, 0) != version
        ):
            return jsonify({
                "error": "Book changed during lookup. Retry."
            }), 503

        if (
            use_cache
            and status == 200
            and epoch == cache_epoch
        ):
            cache[item_id] = data
            cache.move_to_end(item_id)

            if len(cache) > CACHE_LIMIT:
                cache.popitem(last=False)

    return jsonify(data), status, {
        "X-Cache": cache_status
    }


# Called by Catalog before changing book data
@app.route(
    "/cache/invalidate/<int:item_id>",
    methods=["POST"]
)
def invalidate_cache(item_id):
    global cache_invalidations

    data = request.get_json(silent=True) or {}
    token = data.get("token")

    if not isinstance(token, str) or not token:
        return jsonify({
            "error": "Update token is required"
        }), 400

    with cache_lock:

        if item_id in updating_books:

            if updating_books[item_id] == token:
                return jsonify({
                    "message": "Already invalidated"
                }), 200

            return jsonify({
                "error": "Another update is in progress"
            }), 409

        was_cached = item_id in cache

        cache.pop(item_id, None)

        updating_books[item_id] = token

        book_versions[item_id] = (
            book_versions.get(item_id, 0) + 1
        )

        cache_invalidations += 1

    print(
        f"CACHE INVALIDATED: Book {item_id}",
        flush=True
    )

    return jsonify({
        "message": "Cache invalidated",
        "book_id": item_id,
        "was_cached": was_cached
    })


# Called after the database update and synchronization
@app.route(
    "/cache/complete/<int:item_id>",
    methods=["POST"]
)
def complete_update(item_id):

    data = request.get_json(silent=True) or {}
    token = data.get("token")

    with cache_lock:

        if (
            item_id not in updating_books
            or updating_books[item_id] != token
        ):
            return jsonify({
                "error": "Invalid update token"
            }), 409

        cache.pop(item_id, None)

        updating_books.pop(item_id)

        book_versions[item_id] = (
            book_versions.get(item_id, 0) + 1
        )

    print(
        f"UPDATE COMPLETED: Book {item_id}",
        flush=True
    )

    return jsonify({
        "message": "Book update completed",
        "book_id": item_id
    })


@app.route("/cache/stats", methods=["GET"])
def cache_stats():

    with cache_lock:
        total = cache_hits + cache_misses

        hit_rate = (
            cache_hits / total * 100
            if total > 0 else 0
        )

        return jsonify({
            "hits": cache_hits,
            "misses": cache_misses,
            "invalidations": cache_invalidations,
            "size": len(cache),
            "capacity": CACHE_LIMIT,
            "hit_rate": round(hit_rate, 2),
            "cached_books": list(cache.keys()),
            "updating_books": list(updating_books.keys())
        })


@app.route("/cache/clear", methods=["POST"])
def clear_cache():
    global cache_hits, cache_misses
    global cache_invalidations, cache_epoch

    with cache_lock:
        cache.clear()
        cache_hits = 0
        cache_misses = 0
        cache_invalidations = 0
        cache_epoch += 1

    return jsonify({
        "message": "Cache cleared successfully"
    })


# Purchase with Order Round Robin load balancing
@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):

    server = get_order_server()

    print(
        f"Purchase forwarded to: {server}",
        flush=True
    )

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
