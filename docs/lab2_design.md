# Bazar.com – Online Bookstore
## Lab 2 – Design Document

### 1. Introduction

In Lab 2, we continued working on our online bookstore from Lab 1. Our goal was to improve the system by adding replication, load balancing, and caching.

We also added three new books to the Catalog database. We continued using Python, Flask, SQLite, REST APIs, and Docker Compose.

### 2. System Architecture

We extended our previous system to run five containers instead of three.

| Service | Host Port |
|---|---|
| Frontend | 5000 |
| Catalog 1 | 5001 |
| Catalog 2 | 5003 |
| Order 1 | 5002 |
| Order 2 | 5004 |

Each backend replica has its own SQLite database file. The services communicate through HTTP requests using the Docker network.

### 3. Catalog Replication

We created two Catalog servers using the same source code. Each server has its own `books.db` database.

We selected a primary-replica approach. Catalog 1 is the primary server, and Catalog 2 is the secondary server.

All write operations are handled by the primary server. If an update request reaches the secondary server, it forwards the request to the primary.

The primary server sends the updated price and quantity to the secondary server through an internal REST endpoint.

We used a lock to organize write operations and SQLite transactions to update the database.

### 4. Catalog Load Balancing

We implemented Round Robin load balancing in the Frontend.

The Frontend switches between the two Catalog servers when sending search requests and book information requests that are not served from the cache.

We chose Round Robin because it is simple and distributes requests between the two servers.

During our test, we sent six book information requests before enabling caching. Each Catalog server received three requests.

### 5. Frontend Caching

We added an in-memory cache to the Frontend to reduce repeated requests to the Catalog servers.

The cache stores book information, including the book ID as the cache key, title, price, and quantity.

We used an OrderedDict to implement the Least Recently Used (LRU) replacement policy. The cache can store up to 100 books.

When a book is requested:

