# Bazar.com – Online Bookstore
## Design Document

### 1. Introduction

In this project, we developed a simple online bookstore called Bazar.com. The main goal was to build a distributed system where different services work together to complete user requests.

The system allows users to search for books, check their information, and purchase books. We used Python and Flask to build the services, SQLite to store the data, and Docker to run the application.

Instead of putting everything in one application, we divided the project into three services: Catalog, Order, and Frontend.

### 2. System Design

Our project has three main services.

**Catalog Service**

The Catalog service stores information about the books, such as their titles, topics, prices, and quantities. It also handles searching for books and updating their information.

This service runs on port 5001 and uses an SQLite database called `books.db`.

**Order Service**

The Order service handles book purchases. When a user wants to buy a book, this service communicates with the Catalog to check and decrease the available quantity.

After a successful stock update, it saves the purchase information in its own database, `orders.db`.

The Order service runs on port 5002.

**Frontend Service**

The Frontend service receives requests from users and sends them to the correct service.

For example, when a user searches for a book, the Frontend sends the request to the Catalog. When a user purchases a book, the request goes to the Order service.

The Frontend runs on port 5000.

The services communicate using HTTP requests and JSON responses.

### 3. Database

We used SQLite because it is simple to set up and works well for this project.

The Catalog database stores book IDs, titles, topics, prices, and quantities.

The Order database stores the orders that were made, including the book ID and title.

Each backend service has its own database, so the Catalog and Order services manage their data separately.

### 4. How the System Works

The user communicates with the Frontend service.

For searching, the Frontend sends the topic to the Catalog, and the Catalog returns the matching books.

For book information, the Catalog returns the details of the selected book.

For purchasing, the process is:

1. The user sends a purchase request.
2. The Frontend forwards it to the Order service.
3. The Order service asks the Catalog to decrease the book quantity.
4. The Catalog checks if the book exists and is available.
5. If the book is available, the quantity decreases by one.
6. The Order service saves the purchase record.
7. The user receives a message confirming the purchase.

The Order service also prints a message in the format `bought book book_name` when a purchase succeeds.

### 5. Handling Multiple Requests

One important part of the project was handling more than one purchase request at the same time.

We used a database transaction with `BEGIN IMMEDIATE` in the Catalog service. This helps prevent different requests from changing the same book quantity incorrectly.

We tested this by sending three purchase requests at the same time. All three requests succeeded, and the quantity decreased three times.

This showed that the stock update worked correctly in our test.

### 6. Error Handling

We also considered cases where a request cannot be completed.

If a user requests a book that does not exist, the system returns a 404 response.

If a book is out of stock, the purchase request is rejected.

If the Catalog service is unavailable, the Order service returns an error instead of completing the purchase.

One limitation is that updating the stock and saving the order happen in separate services. If saving the order fails after the stock is decreased, the system does not automatically restore the quantity.

### 7. Running the Project

We used Docker Compose to run the three services in separate containers.

To start the project, we run:

`docker compose up -d --build`

After the containers start, we can access the Frontend using `http://localhost:5000`.

We tested the application using PowerShell commands.

### 8. Testing

We tested the main features of the project.

| Test | Result |
|---|---|
| Search for books by topic | Passed |
| Get information about a book | Passed |
| Purchase a book | Passed |
| Check the quantity after purchase | Passed |
| Request a book that does not exist | Passed |
| Send three purchase requests at the same time | Passed |

For example, we purchased book number 2. After the purchase, the remaining quantity was 9. We checked the book information again and confirmed that the quantity was saved as 9.

We also sent three purchase requests at the same time and observed that the quantity decreased three times.

### 9. Future Improvements

There are a few things we could improve in the future.

First, we could add a simple web interface so users can search for books and purchase them without using PowerShell commands.

We could also improve error handling between services. For example, if the stock quantity is decreased but saving the order fails, the system should have a way to restore the quantity.

Another improvement would be adding more tests for concurrent purchases, especially when only one copy of a book is left.

Finally, we could make the service addresses configurable so the application can run more easily on different machines.

### 10. Conclusion

In this project, we built an online bookstore using three separate services. We learned how services communicate through REST APIs and how Docker can be used to run them together.

We also worked with SQLite databases, handled purchase requests, and tested multiple requests happening at the same time.

The project helped us understand how a simple distributed application can be divided into smaller services that work together.