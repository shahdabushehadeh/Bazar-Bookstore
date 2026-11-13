from flask import Flask, jsonify
import requests

app = Flask(__name__)

# عناوين السيرفرات الداخلية في شبكة دوكر
CATALOG_URL = "http://catalog:5001"
ORDER_URL = "http://order:5002"

@app.route("/search/<topic>", methods=["GET"])
def search(topic):
    # تمرير الطلب إلى سيرفر الكتالوج
    response = requests.get(f"{CATALOG_URL}/search/{topic}")
    return jsonify(response.json()), response.status_code

@app.route("/info/<int:item_id>", methods=["GET"])
def info(item_id):
    # تمرير الطلب إلى سيرفر الكتالوج
    response = requests.get(f"{CATALOG_URL}/info/{item_id}")
    return jsonify(response.json()), response.status_code

@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):
    # تمرير الطلب إلى سيرفر الطلبات
    response = requests.post(f"{ORDER_URL}/purchase/{item_id}")
    return jsonify(response.json()), response.status_code

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)