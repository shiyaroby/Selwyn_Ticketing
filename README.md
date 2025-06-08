```markdown
# Selwyn Event Ticketing System - COMP636 Assessment

## Design Decisions

### 1. Template Inheritance
- Decision: Used `base.html` as a parent template for consistent header/navigation across all pages.  
- Reason: Reduces code duplication and simplifies updates. Child templates extend `base.html` and inject content into blocks.

### 2. Form Validation Approach
- Decision: Combined client-side HTML5 validation with server-side checks in Flask. For example, I have used regex for names and date   boundaries.  
- Reason: Ensures data integrity while providing immediate user feedback. Server-side validation prevents invalid submissions.

### 3. Navigation Structure
- Decision: Highlighted active pages using `request.endpoint` to add `active` Bootstrap classes.  
- Reason: Improves UX by visually indicating the current page.

### 4. Sorting Logic
- Decision: Implemented SQL `ORDER BY` for alphabetical sorting of customers and event dates.  
- Reason: Offloads sorting to the database for efficiency. Example:  
  ```sql
  ORDER BY family_name ASC, date_of_birth DESC
  ```
### 5. Age Restriction Enforcement
- **Decision:** Calculated age using `TIMESTAMPDIFF` in SQL during ticket purchases.  
- **Reason:** Ensures age is checked against the event date (not current date) for accuracy.

### 6. Future Events Filtering
- **Decision:** Calculated remaining tickets with `capacity - COALESCE(SUM(tickets_purchased), 0`.  
- **Reason:** Ensures only events with available tickets and future dates are displayed.

### 7. RESTful Routing
- **Decision:** Structured routes like `/customers/<int:customer_id>/tickets`.  
- **Reason:** Follows REST conventions for clarity and maintainability.

### 8. Centralized Validation
- **Decision:** Created `validate_customer_data()` function reused in add/edit routes.  
- **Reason:** Avoids code duplication and ensures consistent validation logic.

### 9. Unified Page for Edit, Add and Search Customer
- **Decision:** Added edit, add and searching of customers in single page. 
- **Reason:** Make the website user-friendly and accessible

### 10. Clickable result for customer ticket summary
- **Decision:** Created a button in the customer list  for ticket summary
- **Reason:** Helps the user to easily navigate to that page

### 11. Updating ticket purchase for each event by each customer
- **Decision:** If the user has purchased tickets for the same event multiple times, the ticket count is updated rather than duplicated.
- **Reason:** To maintain accurate and up-to-date ticket counts per customer for each event, ensuring data consistency and preventing duplicate entries that could lead to incorrect reporting or overbooking.

### 12. Validations considered while adding and updating customer
- **Decision:**
Implemented the following validations:
Name: Must be at least 2 characters long and contain only alphabetic characters.
Date of Birth: Must not be a future date and the customer's age must not exceed 110 years.
Email: Must follow a valid email format and prevented adding duplicate emails.
- **Reason:**
To ensure data integrity, prevent invalid or unrealistic entries, and maintain consistent customer records across the system.

### 13. Validations considered while buying tickets
- **Decision:**
Age Validation: Ensured the customer meets the minimum age requirement as of the event date.
Ticket Availability: Allowed purchase only if the requested number of tickets is available.
- **Reason:**
To ensure data integrity, prevent invalid or unrealistic entries, and maintain consistent customer records across the system.
---

# Image Sources
- **Home Page Image:** Sourced from [Unsplash](https://images.unsplash.com/photo-1524368535928-5b5e00ddc76b).  
  Attribution: Photo by Vishnu R Nair via Unsplash.
- **Logo:** Designed using Canva and saved to static files

---

### Database Questions  

**1. SQL to create the `events` table:**  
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

**2. Relationship setup in `ticket_sales`:**  
The `ticket_sales` table defines foreign keys to link customers and events:  
```sql
FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
FOREIGN KEY (event_id) REFERENCES events(event_id)
```

**3. Create `event_categories` table:**  
```sql
CREATE TABLE event_categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL,
    description TEXT
);
```

**4. Add a new category:**  
```sql
INSERT INTO event_categories (category_name, description)
VALUES ('Workshop', 'Educational hands-on sessions');
```

**5. Integrate `event_categories`:**  
- Add a `category_id` column to the `events` table to reference `event_categories`(by using foreign key constraint)  
- Update existing events and assign the correct category to them.

---

## Website Navigation Structure

The website consists of four main sections, each with specific functionality:

### 1. Home  
The **Home Page** serves as an introduction to the website and includes:
- A brief introduction paragraph  
- A featured home image  
- Two buttons:  
  - **Browse Events**  
  - **Upcoming Events**

---

### 2. All Events  
The **All Events** section allows users to:
- Select an event from a dropdown list of all available events  
- View detailed information about the selected event, including:  
  - **Event Name**  
  - **Event Date**  
  - **Customer Details** (those who have booked for the event)

---

### 3. Customers  
The **Customers** section displays:
- Customer information:
  - First Name  
  - Last Name  
  - Date of Birth  
  - Email  
- Two action buttons per customer:
  - **Tickets** – redirects to the customer's ticket summary page  
  - **Edit** – allows editing of customer details

---

### 4. Book Events  
The **Book Events** section lists:
- All **Upcoming Events** with available tickets  
- A **Buy Tickets** button for each event  
  - Clicking this button redirects to the ticket purchase page  
  - The system verifies:
    - **Customer’s Age**  
    - **Ticket Availability**
