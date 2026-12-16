# Bazar.com – Online Bookstore
## Lab 2 – Design Document

### 1. Introduction

In Lab 2, we continued developing our online bookstore, Bazar.com. Our main goal was to improve the system by adding replication, load balancing, and caching.

We added a second Catalog server and a second Order server. We also implemented Round Robin load balancing to distribute requests between the servers.

Another important part was adding an in-memory cache to the Frontend to reduce repeated requests to the Catalog servers.

We continued using Python, Flask, SQLite, REST APIs, and Docker Compose.

### 2. System Architecture

We extended our system to run five containers instead of three.

| Service | Host Port |
|---|---:|
| Frontend | 5000 |
| Catalog 1 | 5001 |
| Catalog 2 | 5003 |
| Order 1 | 5002 |
| Order 2 | 5004 |

Each backend server uses its own SQLite database file. The services communicate through HTTP requests using the Docker network.

The Frontend receives user requests and forwards them to the Catalog or Order servers.

### 3. Catalog Replication

We created two Catalog servers using the same source code. Each server has its own `books.db` database.

We used a primary-replica approach:

- Catalog 1 is the primary server.
- Catalog 2 is the replica server.

Write operations are handled by the primary server. If an update request reaches the replica, it forwards the request to the primary server.

After updating the database, the primary sends the updated book information, including its price and quantity, to the replica through an internal REST endpoint.

We also used locks and SQLite transactions to organize database updates.

We tested replication by checking the information of the same book on both servers. The results showed that both servers had the same price and quantity.

### 4. Catalog Load Balancing

We implemented Round Robin load balancing in the Frontend to distribute requests between the two Catalog servers.

The Frontend switches between Catalog 1 and Catalog 2 when handling search requests and book information requests that are not served from the cache.

We tested this by sending six book information requests. Each Catalog server received three requests.

This confirmed that Round Robin was distributing the requests between the two servers.

### 5. Frontend Caching

We added an in-memory cache to the Frontend to reduce repeated requests to the Catalog servers.

The cache stores book information using the book ID as the key. The stored information includes the book title, price, and quantity.

We used Python's `OrderedDict` to implement the Least Recently Used (LRU) replacement policy.

The cache has a maximum capacity of 100 books.

When a book is requested:

1. The Frontend checks if the book exists in the cache.
2. If the book is found, the Frontend returns the stored information. This is called a Cache HIT.
3. If the book is not found, the Frontend requests the information from a Catalog server. This is called a Cache MISS.
4. The returned information is stored in the cache for future requests.

We also added a Cache Bypass option to request book information directly without using the cache.

We tested the cache using repeated requests and checked the response headers. The first request returned MISS, while the following requests returned HIT.

### 6. Cache Consistency and Invalidation

One problem with caching is that stored information can become outdated when book data changes.

To handle this problem, we implemented Cache Invalidation.

Before updating a book, the Catalog sends a request to the Frontend to invalidate the cached information.

We used an update token to identify each update operation.

During the update, the Frontend prevents users from receiving old book information. After the database update and synchronization are completed, the Catalog sends a completion request.

The Frontend then allows new requests and removes any old cached information.

We also added protection against old responses being stored in the cache while an update is happening.

We tested this process by updating book information and checking that the primary and replica servers returned the same updated values.

### 7. Order Replication

We added a second Order server to improve the system.

Both Order servers store purchase information in their own SQLite databases.

We implemented order synchronization using an internal REST endpoint. Each order has a unique UUID that helps identify the order during synchronization.

After a successful purchase, the order information is synchronized between the two Order servers.

We tested this by purchasing books and checking the `/orders` endpoint on both servers.

The results showed that both servers returned the same order records.

### 8. Order Load Balancing

We also implemented Round Robin load balancing for purchase requests.

The Frontend switches between the two Order servers when forwarding purchase requests.

We checked the Frontend logs and found that requests were forwarded alternately to:

- `http://order:5002`
- `http://order2:5002`

We also checked the logs of both Order servers and confirmed that purchase requests were processed and order synchronization messages appeared.

### 9. Handling Concurrent Purchases

We tested the system by sending six purchase requests at the same time using a Python script.

At the beginning of this test, book number 5 had four copies available.

The results were:

| Result | Number of Requests |
|---|---:|
| Successful purchases | 4 |
| Rejected purchases | 2 |

The four successful requests reduced the quantity from 4 to 0.

The other two requests were rejected because the book was out of stock.

We also checked the quantity on both Catalog servers. Both returned zero.

This test showed that the system did not allow more purchases than the available stock.

### 10. Performance Testing

We performed several tests to measure the response time of the system.

#### 10.1 Cache Performance

We used a Python script to send 100 requests for each cache mode.

The average results were:

| Cache Mode | Average Response Time |
|---|---:|
| Cache MISS | 25.414 ms |
| Cache HIT | 21.323 ms |
| Cache BYPASS | 27.278 ms |

The results showed that Cache HIT had the lowest average response time in our test.

We also saved the individual response times in `performance_results.csv`.

![Cache Average Comparison](cache_average_comparison.png)

![Cache Response Distribution](cache_response_distribution.png)

#### 10.2 Cache Invalidation Performance

We tested the time needed for the cache invalidation and completion operations.

We performed 100 iterations using a Python script.

The average results were:

| Operation | Average Time |
|---|---:|
| Invalidation | 17.844 ms |
| Completion | 15.476 ms |
| Total | 33.320 ms |

These results show the time needed to complete the two cache operations in our test.

![Cache Invalidation Performance](invalidation_overhead.png)

#### 10.3 Purchase Performance

We also tested the purchase operation using ten requests.

All ten purchases were successful.

The results were:

| Measurement | Result |
|---|---:|
| Number of requests | 10 |
| Successful purchases | 10 |
| Average response time | 86.012 ms |
| Minimum response time | 68.237 ms |
| Maximum response time | 104.141 ms |
| Median response time | 88.861 ms |

We saved the results in `buy_performance_results.csv`.

![Purchase Performance](buy_performance.png)

### 11. Testing Results

We tested the main features that we implemented in Lab 2.

| Test | Result |
|---|---|
| Catalog replication | Passed |
| Catalog Round Robin | Passed |
| Cache HIT and MISS | Passed |
| Cache Bypass | Passed |
| Cache invalidation | Passed |
| Cache completion | Passed |
| Order replication | Passed |
| Order Round Robin | Passed |
| Concurrent purchase test | Passed |
| Purchase performance test | Passed |
| Catalog quantity synchronization | Passed |

We also saved test scripts, CSV results, graphs, and execution logs in the `docs` folder.

### 12. Post-Invalidation Test

We also tested the request response time after cache invalidation.

We sent 20 requests. Before each request, we updated the book information to invalidate the cached data.

All 20 requests returned Cache MISS, which means the Frontend requested fresh data from the Catalog server.

The results were:

| Measurement | Result |
|---|---:|
| Number of requests | 20 |
| Cache MISS | 20 |
| Average response time | 17.267 ms |
| Minimum response time | 7.024 ms |
| Maximum response time | 30.139 ms |

This test shows that the cache invalidation process works correctly in our tests.

### 13. Conclusion

In Lab 2, we improved our online bookstore by adding replication, load balancing, and caching.

We created two Catalog servers and two Order servers, and used Round Robin to distribute requests between them.

We also implemented an LRU cache and added cache invalidation to keep book information updated.

Finally, we tested concurrent purchases, server synchronization, and system performance.

Through this lab, we learned more about distributed systems and how multiple services can work together to handle requests and share data.