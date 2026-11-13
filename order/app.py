from flask import Flask, jsonify
import requests
import sqlite3
import os

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "orders.db")

# إعداد قاعدة البيانات
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, book_id INTEGER, book_title TEXT)")
    conn.commit()
    conn.close()

init_db()

@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):
    # 1. الاتصال بسيرفر الكتالوج للتأكد من توفر الكتاب
    # ملاحظة: نستخدم اسم الحاوية 'catalog' وليس localhost لأننا داخل شبكة دوكر
    try:
        response = requests.get(f"http://catalog:5001/info/{item_id}")
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Catalog server is down"}), 500

    if response.status_code == 404:
        return jsonify({"error": "Book not found"}), 404

    book_data = response.json()
    quantity = book_data.get("quantity", 0)
    title = book_data.get("title", "Unknown")

    # 2. التحقق من المخزون
    if quantity <= 0:
        return jsonify({"error": "Book out of stock"}), 400

    # 3. تحديث الكمية في الكتالوج (إنقاص 1)
    update_response = requests.put(
        f"http://catalog:5001/update/{item_id}",
        json={"quantity": quantity - 1}
    )

    if update_response.status_code != 200:
        return jsonify({"error": "Failed to update catalog"}), 500

    # 4. تسجيل الطلب في قاعدة بيانات الطلبات
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO orders (book_id, book_title) VALUES (?, ?)", (item_id, title))
    conn.commit()
    conn.close()

    # 5. طباعة رسالة في السجل (مطلوب في الواجب)
    print(f"bought book {title}")

    return jsonify({
        "message": "Purchase successful",
        "book": title,
        "remaining_quantity": quantity - 1
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=True)