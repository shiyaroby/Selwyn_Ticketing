```markdown
# Selwyn Event Ticketing System - COMP636 Assessment

## Design Decisions

### 1. Template Inheritance
- **Decision**: Used `base.html` as a parent template for consistent header/navigation across all pages.  
- **Reason**: Reduces code duplication and simplifies updates. Child templates extend `base.html` and inject content into blocks.

### 2. Form Validation Approach
- **Decision:** Combined client-side HTML5 validation with server-side checks in Flask. For example, I have used regex for names and date   boundaries.  
- **Reason:** Ensures data integrity while providing immediate user feedback. Server-side validation prevents invalid submissions.

### 3. Navigation Structure
- **Decision:** Highlighted active pages using `request.endpoint` to add `active` Bootstrap classes.  
- **Reason:** Improves UX by visually indicating the current page.

### 4. Sorting Logic
- **Decision:** Implemented SQL `ORDER BY` for alphabetical sorting of customers and event dates.  
- **Reason:** Offloads sorting to the database for efficiency. Example:  
  ```sql
  ORDER BY family_name ASC, date_of_birth DESC
  ```

### 5. Age Restriction Enforcement
- **Decision:** Calculated age using `TIMESTAMPDIFF` in SQL during ticket purchases.  
- **Reason:** Ensures age is checked against the event date (not current date) for accuracy.

### 6. Bootstrap Styling
- **Decision:** Used Bootstrap classes exclusively for styling (no custom CSS).  
- **Reason:** Complies with project constraints and ensures a professional, responsive design.

### 7. Database Connection Management
- **Decision:** Created a reusable `getCursor()` function to handle MySQL connections.  
- **Reason:** Reduces overhead by reusing connections and simplifies error handling.

### 8. Future Events Filtering
- **Decision:** Calculated remaining tickets with `capacity - COALESCE(SUM(tickets_purchased), 0`.  
- **Reason:** Ensures only events with available tickets and future dates are displayed.

### 9. RESTful Routing
- **Decision:** Structured routes like `/customers/<int:customer_id>/tickets`.  
- **Reason:** Follows REST conventions for clarity and maintainability.

### 10. Centralized Validation
- **Decision:** Created `validate_customer_data()` function reused in add/edit routes.  
- **Reason:** Avoids code duplication and ensures consistent validation logic.

---

# Image Sources
- **Home Page Image:** Sourced from [Unsplash](https://images.unsplash.com/photo-1524368535928-5b5e00ddc76b).  
  Attribution: Photo by Vishnu R Nair via Unsplash.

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
- Add a `category_id` column to the `events` table to reference `event_categories`.  

---

### Notes on Sample Data  
- **Customers**: 20 entries with valid emails and birthdates.  
- **Events**: 5 events with age restrictions, capacities, and future dates.  
- **Ticket Sales**: Purchases respect event capacities (e.g., Event 1 has 30/50 tickets sold).  

```
