
# Selwyn Event Ticketing System - COMP636 Assessment

## Design Decisions

### 1. Template Inheritance
- **Decision:** Used `base.html` as a parent template for consistent header/navigation across all pages.  
- **Reason:** Reduces code duplication and simplifies updates. Child templates extend `base.html` and inject content into blocks.

### 2. Form Validation Approach
- **Decision:** Combined client-side HTML5 validation with server-side checks in Flask (e.g., regex for names and date boundaries).  
- **Reason:** Ensures data integrity while providing immediate user feedback. Server-side validation prevents invalid submissions.

### 3. Navigation Structure
- **Decision:** Highlighted active pages using `request.endpoint` to add `active` Bootstrap classes.  
- **Reason:** Improves UX by visually indicating the current page.

### 4. Sorting Logic
- **Decision:** Implemented SQL `ORDER BY` for alphabetical sorting of customers and event dates.  
- **Reason:** Offloads sorting to the database for efficiency.  
  ```sql
  ORDER BY family_name ASC, date_of_birth DESC
  ```

### 5. Age Restriction Enforcement
- **Decision:** Calculated age using `TIMESTAMPDIFF` in SQL during ticket purchases.  
- **Reason:** Ensures age is checked against the event date (not the current date) for accuracy.

### 6. Future Events Filtering
- **Decision:** Calculated remaining tickets using `capacity - COALESCE(SUM(tickets_purchased), 0)`.  
- **Reason:** Ensures only events with available tickets and future dates are displayed.

### 7. RESTful Routing
- **Decision:** Structured routes like `/customers/<int:customer_id>/tickets`.  
- **Reason:** Follows REST conventions for clarity and maintainability.

### 8. Centralized Validation
- **Decision:** Created a `validate_customer_data()` function reused in add/edit routes.  
- **Reason:** Avoids code duplication and ensures consistent validation logic.

### 9. Unified Page for Edit, Add, and Search Customer
- **Decision:** Integrated editing, adding, and searching for customers into a single page.  
- **Reason:** To make the website more user-friendly and accessible.

### 10. Clickable Result for Customer Ticket Summary
- **Decision:** Created a button in the customer list to access each customer's ticket summary.  
- **Reason:** Allows users to easily navigate to that page.

### 11. Updating Ticket Purchases per Customer per Event
- **Decision:** If a user purchases tickets for the same event multiple times, the ticket count is updated rather than duplicated.  
- **Reason:** To maintain accurate and up-to-date ticket counts per customer per event, ensuring data consistency and preventing duplicate entries.

### 12. Customer Data Validations (Add & Update)
- **Decision:** Implemented the following validations:  
  - **Name:** At least 2 characters, alphabetic only  
  - **Date of Birth:** Must not be in the future, and age must not exceed 110 years  
  - **Email:** Must be valid format and not duplicate existing entries  
- **Reason:** Ensures data integrity and prevents invalid or unrealistic entries.

### 13. Ticket Purchase Validations
- **Decision:**  
  - **Age Validation:** Ensures customer meets minimum age as of the event date  
  - **Ticket Availability:** Allows purchase only if enough tickets are available  
- **Reason:** Prevents overbooking and ensures age compliance based on event-specific rules.

---

# Image Sources
- **Home Page Image:** Sourced from [Unsplash](https://images.unsplash.com/photo-1524368535928-5b5e00ddc76b)  
  Attribution: Photo by Vishnu R Nair via Unsplash  
- **Logo:** Designed using Canva and saved in the static files directory

---

## Database Questions

### 1. SQL to Create the `events` Table
```sql
CREATE TABLE events (
    event_id INT,
    event_name VARCHAR(100),
    age_restriction INT,
    capacity INT,
    event_date DATE,
    PRIMARY KEY (event_id)
);
```

### 2. Relationship Setup in `ticket_sales`
The `ticket_sales` table defines foreign keys to link customers and events:
```sql
FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
FOREIGN KEY (event_id) REFERENCES events(event_id)
```

### 3. Create `event_categories` Table
```sql
CREATE TABLE event_categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL,
    description TEXT
);
```

### 4. Add a New Category
```sql
INSERT INTO event_categories (category_name, description)
VALUES ('Workshop', 'Educational hands-on sessions');
```

### 5. Integrate `event_categories` with Events
- Add a `category_id` column to the `events` table and reference it via a foreign key constraint  
- Update existing events to assign appropriate categories

---

## Website Navigation Structure

The website consists of four main sections, each with specific functionality:

### 1. 🏠 Home  
The **Home Page** serves as an introduction and includes:
- A short welcome paragraph  
- A featured image  
- Two buttons:  
  - **Browse Events**  
  - **Upcoming Events**

---

### 2. 📅 All Events  
The **All Events** section allows users to:
- Select an event from a dropdown  
- View details of the selected event:
  - **Event Name**  
  - **Event Date**  
  - **Customer Details** (who booked the event)

---

### 3. 👤 Customers  
The **Customers** section displays:
- Customer details:
  - First Name  
  - Last Name  
  - Date of Birth  
  - Email  
- Buttons per customer:
  - **Tickets** – redirects to the ticket summary  
  - **Edit** – allows modification of customer data

---

### 4. 🎟️ Book Events  
The **Book Events** section lists:
- Upcoming events with available tickets  
- A **Buy Tickets** button for each event:
  - Redirects to the purchase page  
  - Enforces:
    - **Minimum Age Requirement**  
    - **Ticket Availability**
