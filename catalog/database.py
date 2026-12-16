
import sqlite3
import os

# Database file location
DB_PATH = os.path.join(os.path.dirname(__file__), "books.db")


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            topic TEXT NOT NULL,
            price REAL NOT NULL CHECK(price >= 0),
            quantity INTEGER NOT NULL CHECK(quantity >= 0)
        )
    """)

    books = [
        (1, "How to get a good grade in DOS in 40 minutes a day",
         "distributed systems", 40, 5),

        (2, "RPCs for Noobs",
         "distributed systems", 50, 5),

        (3, "Xen and the Art of Surviving Undergraduate School",
         "undergraduate school", 35, 5),

        (4, "Cooking for the Impatient Undergrad",
         "undergraduate school", 30, 5),

        # New books added in Lab 2
        (5, "How to finish Project 3 on time",
         "distributed systems", 45, 10),

        (6, "Why theory classes are so hard.",
         "undergraduate school", 35, 10),

        (7, "Spring in the Pioneer Valley",
         "undergraduate school", 25, 10)
    ]

    connection.executemany("""
        INSERT OR IGNORE INTO books
        (id, title, topic, price, quantity)
        VALUES (?, ?, ?, ?, ?)
    """, books)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully!")
