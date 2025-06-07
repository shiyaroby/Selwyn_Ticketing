from flask import Flask
from flask import render_template
from flask import request
from flask import redirect
from flask import url_for
from flask import flash
from datetime import date, datetime, timedelta
import MySQLdb
from MySQLdb.cursors import DictCursor
import connect
import re

app = Flask(__name__)
app.secret_key = "my-secret-key@20"  
connection = None
cursor = None

def getCursor():
    global connection
    global cursor

    if connection is None:
        connection = MySQLdb.connect(
            user=connect.dbuser,
            password=connect.dbpass,
            host=connect.dbhost,
            database=connect.dbname,
            port=int(connect.dbport),
            autocommit=True
        )
    cursor = connection.cursor(DictCursor)
    return cursor


@app.route("/")
def home():
    ''' Home route that displays the main landing page. '''
    return render_template("home.html")


@app.route("/events", methods=["GET"])
def events():
    ''' Displays a list of all events from the database. '''
    cursor = getCursor()
    if request.method=="GET":
        # Lists the events        
        qstr = "select event_id, event_name from events;" 
        cursor.execute(qstr)        
        events = cursor.fetchall()

        return render_template("events.html", events=events)

@app.route("/events/customerlist", methods=["GET", "POST"])
def eventcustomerlist():
    ''' Shows a list of customers(along with their name, date of birth, email and the ticket summary link)  who purchased tickets for a selected event. '''
    # Fetch event_id from either POST or GET
    if request.method == "POST":
        event_id = request.form.get('event_id')
    else:  # GET
        event_id = request.args.get('event_id')

    # If no event_id is provided, redirect to events list (or show an error)
    if not event_id:
        flash("No event selected.")
        return redirect(url_for('events'))

    cursor = getCursor()

    # Fetch event details
    cursor.execute("SELECT event_name, event_date FROM events WHERE event_id = %s;", (event_id,))
    event = cursor.fetchone()

    if event:
        event_name = event['event_name']
        event_date = event['event_date'].strftime('%d %b %Y')  # NZ date format
    else:
        event_name = "Event Not Found"
        event_date = ""

    # Fetch customers and their ticket purchases for the event
    cursor.execute("""
        SELECT 
            c.customer_id, 
            c.first_name, 
            c.family_name, 
            c.date_of_birth, 
            c.email,
            SUM(ts.tickets_purchased) AS total_tickets
        FROM customers c
        INNER JOIN ticket_sales ts ON c.customer_id = ts.customer_id
        WHERE ts.event_id = %s
        GROUP BY c.customer_id
        ORDER BY c.family_name ASC, c.date_of_birth DESC;
    """, (event_id,))
    customerlist = cursor.fetchall()

    # Render the template with the event details and customer list
    return render_template("eventcustomerlist.html", 
                           event_id=event_id,
                           event_name=event_name, 
                           event_date=event_date, 
                           customerlist=customerlist)

@app.route("/customers", methods=["GET", "POST"])
def customers():
    ''' Lists all customers or filters by name based on search input. '''
    cursor = getCursor()
    search_term = request.form.get('search', '')  # Get search term or empty string
    
    if request.method == "POST" and search_term:
        # Handle search
        like_term = f"%{search_term}%"
        cursor.execute("""
            SELECT customer_id, first_name, family_name, date_of_birth, email 
            FROM customers 
            WHERE first_name LIKE %s OR family_name LIKE %s 
            ORDER BY family_name ASC, date_of_birth DESC;
        """, (like_term, like_term))
        customerlist = cursor.fetchall()
        return render_template("customers.html", 
                            customerlist=customerlist, 
                            searched=True,
                            search_query=search_term)  # Pass the original search term
    else:
        # Handle normal GET request or empty search
        cursor.execute("SELECT customer_id, first_name, family_name, date_of_birth, email FROM customers ORDER BY family_name ASC, date_of_birth DESC;")
        customerlist = cursor.fetchall()
        return render_template("customers.html", 
                            customerlist=customerlist,
                            searched=False,
                            search_query=search_term)

@app.route("/customers/<int:customer_id>/tickets")
def customertickets(customer_id):
    ''' Shows a customer's ticket purchase history, including event names and totals. '''
    cursor = getCursor()
    # Get customer details
    cursor.execute("SELECT * FROM customers WHERE customer_id = %s;", (customer_id,))
    customer = cursor.fetchone()
    
    # Get ticket purchases
    cursor.execute("""
        SELECT e.event_name, e.event_date, ts.tickets_purchased 
        FROM ticket_sales ts
        JOIN events e ON ts.event_id = e.event_id
        WHERE ts.customer_id = %s;
    """, (customer_id,))
    tickets = cursor.fetchall()
    source = request.args.get('source')
    total = sum(t['tickets_purchased'] for t in tickets)
    event_id = request.args.get("event_id") 
    return render_template("customertickets.html", customer=customer, tickets=tickets, total=total, source=source, event_id = event_id)

def is_valid_name(name):
    ''' Checks that a name is at least 2 characters and contains only letters. '''
    return re.fullmatch(r"[A-Za-z]{2,}", name) is not None

def calculate_age(birth_date, today):
    ''' Calculates age given a birth date and the current date. '''
    age = today.year - birth_date.year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age

def validate_customer_data(first_name, family_name, date_of_birth_str, email, existing_customer_id=None):
    ''' Validates first name, family name, email format, and birth date range. Returns errors if any. '''
    errors = {}
    errors = {}
    today = date.today()
    
    # Name validation
    if not is_valid_name(first_name):
        errors['first_name'] = "First name must be at least 2 letters and only contain letters."
    if not is_valid_name(family_name):
        errors['family_name'] = "Family name must be at least 2 letters and only contain letters."
    
    # Email validation
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
        errors['email'] = "Invalid email format."
    
    # Date validation
    if not date_of_birth_str:
        errors['date_of_birth'] = "Date of birth is required."
    else:
        try:
            date_of_birth = datetime.strptime(date_of_birth_str, '%Y-%m-%d').date()

            if date_of_birth > today:
                errors['date_of_birth'] = "Date of birth cannot be in the future."
            else:
                # Calculate exact cutoff date 110 years ago from today (same day, month)
                try:
                    max_valid_dob = today.replace(year=today.year - 110)
                except ValueError:
                    # Handles leap year issue (e.g., Feb 29 to Feb 28)
                    max_valid_dob = today.replace(year=today.year - 110, day=28)

                if date_of_birth < max_valid_dob:
                    errors['date_of_birth'] = "Date of birth cannot be more than 110 years ago."

        except ValueError:
            errors['date_of_birth'] = "Invalid date format."
    
    return errors

@app.route("/customers/add", methods=["GET", "POST"])
def addcustomer():
    ''' Adds a new customer to the database after validating inputs and ensuring email uniqueness. '''
    cursor = getCursor()
    today = datetime.now().date()
    min_birth_date = (today - timedelta(days=110*365)).isoformat()
    
    if request.method == "POST":
        first_name = request.form.get('first_name').title().strip()
        family_name = request.form.get('family_name').title().strip()
        date_of_birth_str = request.form.get('date_of_birth')
        email = request.form.get('email')
        
        # Validate input
        errors = validate_customer_data(first_name, family_name, date_of_birth_str, email)
        
        # Check for duplicate email
        
        cursor.execute("SELECT COUNT(*) as count FROM customers WHERE email = %s", (email,))
        if cursor.fetchone()['count'] > 0:
            errors['email'] = "Email already exists. Please use a different email."
        
        if errors:            
            return render_template("addcustomer.html", 
                                 errors=errors,
                                 form_data=request.form,
                                 today=today.isoformat(), 
                                 min_birth_date=min_birth_date)
        
        # Get next customer ID
        cursor.execute("SELECT MAX(customer_id) AS max_id FROM customers;")
        max_id = cursor.fetchone()['max_id']
        new_id = max_id + 1 if max_id else 1

        # Insert new customer
        data = {
            'customer_id': new_id,
            'first_name': first_name,
            'family_name': family_name,
            'date_of_birth': date_of_birth_str,
            'email': email
        }

        cursor.execute("""
            INSERT INTO customers 
            (customer_id, first_name, family_name, date_of_birth, email)
            VALUES (%(customer_id)s, %(first_name)s, %(family_name)s, 
                    %(date_of_birth)s, %(email)s);
        """, data)
        flash("Customer added succesully", "success")

        return redirect(url_for('customers'))
    return render_template("addcustomer.html", 
                         today=today.isoformat(), 
                         errors={},
                         min_birth_date=min_birth_date)
    
@app.route("/customers/edit/<int:customer_id>", methods=["GET", "POST"])
def editcustomer(customer_id):
    ''' Edits customer details with validation and updates the record in the database. '''
    cursor = getCursor()
    today = datetime.now().date()
    min_birth_date = (today - timedelta(days=110*365)).isoformat()
    
    if request.method == "POST":
        first_name = request.form.get('first_name').title()
        family_name = request.form.get('family_name').title()
        date_of_birth_str = request.form.get('date_of_birth')
        email = request.form.get('email')
        
        # Validate input
        errors = validate_customer_data(first_name, family_name, date_of_birth_str, email, customer_id)
        
        # Check for duplicate email (excluding current customer)
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM customers 
            WHERE email = %s AND customer_id != %s
        """, (email, customer_id))
        if cursor.fetchone()['count'] > 0:
            errors['email'] = "Email already exists. Please use a different email."
        
        if errors:
            
            cursor.execute("SELECT * FROM customers WHERE customer_id = %s", (customer_id,))
            customer = cursor.fetchone()
            return render_template("editcustomer.html", 
                                customer=customer,
                                errors=errors,
                                today=today.isoformat(),
                                min_birth_date=min_birth_date)

        # Update customer
        data = {
            'first_name': first_name,
            'family_name': family_name,
            'date_of_birth': date_of_birth_str,
            'email': email,
            'customer_id': customer_id
        }

        cursor.execute("""
            UPDATE customers 
            SET first_name = %(first_name)s,
                family_name = %(family_name)s,
                date_of_birth = %(date_of_birth)s,
                email = %(email)s
            WHERE customer_id = %(customer_id)s
        """, data)

        flash("Customer updated succesully", "success")
        return redirect(url_for('customers'))

    # GET request
    cursor.execute("SELECT * FROM customers WHERE customer_id = %s", (customer_id,))
    customer = cursor.fetchone()
    return render_template("editcustomer.html", 
                         customer=customer,
                         errors={},
                         today=today.isoformat(),
                         min_birth_date=min_birth_date)


@app.route("/futureevents")
def futureevents():
    ''' Lists all future events that have available tickets. '''
    cursor = getCursor()
    cursor.execute("""
        SELECT e.event_id, e.event_name, e.event_date, e.age_restriction,
               e.capacity - COALESCE(SUM(ts.tickets_purchased), 0) AS remaining
        FROM events e
        LEFT JOIN ticket_sales ts ON e.event_id = ts.event_id
        WHERE e.event_date > CURDATE()
        GROUP BY e.event_id
        HAVING remaining > 0
        ORDER BY e.event_date;
    """)
    events = cursor.fetchall()
    return render_template("futureevents.html", events=events)

@app.route("/tickets/buy", methods=["GET", "POST"])
def buytickets():
    ''' Allows a user to purchase tickets for a future event, validating age and availability. '''
    cursor = getCursor()
    form_errors = {}
    
    # Get event_id from either GET or POST (in case of form validation errors)
    event_id = request.args.get('event_id') or request.form.get('event_id')
    
    if not event_id:
        flash("No event selected", "error")
        return redirect(url_for('futureevents'))
    
    # Fetch the event details (used for both GET and POST)
    cursor.execute("""
        SELECT e.event_id, e.event_name, e.event_date, 
               e.capacity - COALESCE(SUM(ts.tickets_purchased), 0) AS remaining,
               e.age_restriction
        FROM events e
        LEFT JOIN ticket_sales ts ON e.event_id = ts.event_id
        WHERE e.event_id = %s
        GROUP BY e.event_id
        HAVING remaining > 0 AND e.event_date > CURDATE();
    """, (event_id,))
    event = cursor.fetchone()
    
    if not event:
        flash("Invalid event or no tickets available", "error")
        return redirect(url_for('futureevents'))
    
    # Get customers list
    cursor.execute("SELECT customer_id, first_name, family_name FROM customers ORDER BY family_name;")
    customers = cursor.fetchall()
    
    if request.method == "POST":
        # Get form data
        customer_id = request.form.get('customer_id')
        tickets_str = request.form.get('tickets')
        
        # Validate inputs
        if not customer_id:
            form_errors['customer_id'] = "Please select a customer"
        
        try:
            tickets = int(tickets_str) if tickets_str else 0
            if tickets < 1:
                form_errors['tickets'] = "Must purchase at least 1 ticket"
            elif tickets > event['remaining']:
                form_errors['tickets'] = f"Only {event['remaining']} tickets available"
        except ValueError:
            form_errors['tickets'] = "Please enter a valid number of tickets"
        
        if not form_errors:
            # Check age restriction
            cursor.execute("""
                SELECT TIMESTAMPDIFF(YEAR, c.date_of_birth, e.event_date) AS age
                FROM customers c, events e
                WHERE c.customer_id = %s AND e.event_id = %s;
            """, (customer_id, event_id))
            result = cursor.fetchone()

            if not result:
                flash("Invalid customer selected", "error")
            elif result['age'] < event['age_restriction']:
                form_errors['customer_id'] = f"Customer does not meet the age requirement (must be {event['age_restriction']}+)"
            else:
                try:
                # Check if the customer already booked tickets
                    cursor.execute("""
                        SELECT ticket_sales_id, tickets_purchased 
                        FROM ticket_sales 
                        WHERE customer_id = %s AND event_id = %s;
                    """, (customer_id, event_id))
                    existing = cursor.fetchone()

                    if existing:
                        new_total = existing['tickets_purchased'] + tickets
                        cursor.execute("""
                            UPDATE ticket_sales
                            SET tickets_purchased = %s
                            WHERE ticket_sales_id = %s;
                        """, (new_total, existing['ticket_sales_id']))
                        flash(f"Successfully purchased {tickets} tickets for {event['event_name']}!", "success")
                    else:
                        cursor.execute("""
                            INSERT INTO ticket_sales (customer_id, event_id, tickets_purchased)
                            VALUES (%s, %s, %s);
                        """, (customer_id, event_id, tickets))
                        flash(f"Successfully purchased {tickets} tickets for {event['event_name']}!", "success")

                    return redirect(url_for('futureevents'))

                except Exception as e:
                    flash(f"Error processing purchase: {str(e)}", "error")

        
        # If we have errors, fall through to re-render the form
    
    return render_template("buytickets.html", 
                         event=event, 
                         customers=customers, 
                         form_errors=form_errors,
                         form_data=request.form if request.method == "POST" else None)