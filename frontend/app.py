
from flask import Flask, jsonify, request
import requests
from threading import Lock
from collections import OrderedDict
from urllib.parse import quote

app = Flask(__name__)

# Server replicas
CATALOG_SERVERS = [
    "http://catalog:5001",
    "http://catalog2:5001"
]

ORDER_SERVERS = [
    "http://order:5002",
    "http://order2:5002"
]

# Round Robin
catalog_index = 0
catalog_lock = Lock()

# In-memory cache with LRU replacement
cache = OrderedDict()
cache_lock = Lock()
CACHE_LIMIT = 100

cache_hits = 0
cache_misses = 0


def get_catalog_server():
    global catalog_index

    with catalog_lock:
        server = CATALOG_SERVERS[catalog_index]
        catalog_index = (
            catalog_index + 1
        ) % len(CATALOG_SERVERS)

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

    # Disable caching for performance experiments
    use_cache = request.args.get("cache", "1") != "0"

    if not use_cache:
        print(
            f"CACHE BYPASS: Book {item_id}",
            flush=True
        )

        data, status = catalog_request(
            f"/info/{item_id}"
        )

        return jsonify(data), status, {
            "X-Cache": "BYPASS"
        }

    # Check the cache first
    with cache_lock:

        if item_id in cache:
            cache_hits += 1
            cache.move_to_end(item_id)

            print(
                f"CACHE HIT: Book {item_id}",
                flush=True
            )

            return jsonify(cache[item_id]), 200, {
                "X-Cache": "HIT"
            }

        cache_misses += 1

    print(
        f"CACHE MISS: Book {item_id}",
        flush=True
    )

    data, status = catalog_request(
        f"/info/{item_id}"
    )

    # Store successful responses
    if status == 200:
        with cache_lock:
            cache[item_id] = data
            cache.move_to_end(item_id)

            if len(cache) > CACHE_LIMIT:
                cache.popitem(last=False)

    return jsonify(data), status, {
        "X-Cache": "MISS"
    }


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
            "size": len(cache),
            "capacity": CACHE_LIMIT,
            "hit_rate": round(hit_rate, 2),
            "cached_books": list(cache.keys())
        })


@app.route("/cache/clear", methods=["POST"])
def clear_cache():
    global cache_hits, cache_misses

    with cache_lock:
        cache.clear()
        cache_hits = 0
        cache_misses = 0

    return jsonify({
        "message": "Cache cleared successfully"
    })


@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):

    # Use first order replica until synchronization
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
