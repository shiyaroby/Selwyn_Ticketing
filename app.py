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
# to be checked!!!!!!!!!!!!!
app.secret_key = "your-secret-key"  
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
    return render_template("home.html")


@app.route("/events", methods=["GET"])
def events():
    cursor = getCursor()
    if request.method=="GET":
        # Lists the events        
        qstr = "select event_id, event_name from events;" 
        cursor.execute(qstr)        
        events = cursor.fetchall()

        return render_template("events.html", events=events)

@app.route("/events/customerlist", methods=["GET", "POST"])
def eventcustomerlist():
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

@app.route("/customers")
def customers():
    cursor = getCursor()
    # Fetch all customers sorted by family name and date of birth
    cursor.execute("""
        SELECT customer_id, first_name, family_name, date_of_birth, email 
        FROM customers 
        ORDER BY family_name ASC, date_of_birth DESC;
    """)
    customerlist = cursor.fetchall()
    return render_template("customers.html", customerlist=customerlist)

@app.route("/customers/<int:customer_id>/tickets")
def customertickets(customer_id):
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
    
    total = sum(t['tickets_purchased'] for t in tickets)
    source = request.args.get('source')
    event_id = request.args.get("event_id") 
    return render_template("customertickets.html", customer=customer, tickets=tickets, total=total, source=source, event_id = event_id)

@app.route("/customers/search", methods=["GET", "POST"])
def customersearch():
    cursor = getCursor()
    if request.method == "POST":
        search_term = f"%{request.form.get('search')}%"
        cursor.execute("""
            SELECT customer_id, first_name, family_name, email 
            FROM customers 
            WHERE first_name LIKE %s OR family_name LIKE %s 
            ORDER BY family_name ASC;
        """, (search_term, search_term))
        results = cursor.fetchall()
        return render_template("customersearch.html", results=results)
    return render_template("customersearch.html")

def is_valid_name(name):
    return re.fullmatch(r"[A-Za-z]{2,}", name) is not None

@app.route("/customers/add", methods=["GET", "POST"])
def addcustomer():
    cursor = getCursor()
    if request.method == "POST":
        first_name = request.form.get('first_name')
        family_name = request.form.get('family_name')

        if not (is_valid_name(first_name) and is_valid_name(family_name)):
            flash("Names must be at least 2 letters and contain only alphabetical characters.")
            return render_template("addcustomer.html")

        # Get next available customer_id
        cursor.execute("SELECT MAX(customer_id) AS max_id FROM customers;")
        max_id = cursor.fetchone()['max_id']
        new_id = max_id + 1 if max_id else 1

        data = {
            'customer_id': new_id,
            'first_name': first_name,
            'family_name': family_name,
            'date_of_birth': request.form.get('date_of_birth'),
            'email': request.form.get('email')
        }

        cursor.execute("""
            INSERT INTO customers 
            (customer_id, first_name, family_name, date_of_birth, email)
            VALUES (%(customer_id)s, %(first_name)s, %(family_name)s, 
                    %(date_of_birth)s, %(email)s);
        """, data)
        return redirect(url_for('customers'))

    return render_template("addcustomer.html")

def is_valid_name(name):
    return re.fullmatch(r"[A-Za-z]{2,}", name) is not None

@app.route("/customers/edit/<int:customer_id>", methods=["GET", "POST"])
def editcustomer(customer_id):
    cursor = getCursor()
    if request.method == "POST":
        first_name = request.form.get('first_name')
        family_name = request.form.get('family_name')
        date_of_birth = request.form.get('date_of_birth')
        email = request.form.get('email')

        # Validation for both names
        if not is_valid_name(first_name):
            flash("First name must be at least 2 letters and only contain letters.")
            return redirect(request.url)

        if not is_valid_name(family_name):
            flash("Family name must be at least 2 letters and only contain letters.")
            return redirect(request.url)

        data = {
            'first_name': first_name,
            'family_name': family_name,
            'date_of_birth': date_of_birth,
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

        return redirect(url_for('customers'))

    # GET logic
    cursor.execute("SELECT * FROM customers WHERE customer_id = %s", (customer_id,))
    customer = cursor.fetchone()
    return render_template("editcustomer.html", customer=customer)

@app.route("/futureevents")
def futureevents():
    cursor = getCursor()
    cursor.execute("""
        SELECT e.event_id, e.event_name, e.event_date, 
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
    cursor = getCursor()
    if request.method == "GET":
        # Fetch future events with available tickets
        cursor.execute("""
            SELECT e.event_id, e.event_name, e.event_date, 
                   e.capacity - COALESCE(SUM(ts.tickets_purchased), 0) AS remaining
            FROM events e
            LEFT JOIN ticket_sales ts ON e.event_id = ts.event_id
            WHERE e.event_date > CURDATE()
            GROUP BY e.event_id
            HAVING remaining > 0
            ORDER BY e.event_date;
        """)
        events = cursor.fetchall()
        cursor.execute("SELECT customer_id, first_name, family_name FROM customers;")
        customers = cursor.fetchall()
        return render_template("buytickets.html", events=events, customers=customers)
    elif request.method == "POST":
        # Process ticket purchase
        event_id = request.form.get('event_id')
        customer_id = request.form.get('customer_id')
        tickets = int(request.form.get('tickets'))

        # Check age restriction
        cursor.execute("""
            SELECT TIMESTAMPDIFF(YEAR, c.date_of_birth, e.event_date) AS age, 
                e.age_restriction, e.capacity
            FROM customers c, events e
            WHERE c.customer_id = %s AND e.event_id = %s;
        """, (customer_id, event_id))
        result = cursor.fetchone()
        if result['age'] < result['age_restriction']:
            flash("Customer does not meet the age requirement.")
            return redirect(url_for('buytickets'))

        # Check ticket availability
        cursor.execute("""
            SELECT e.capacity - COALESCE(SUM(ts.tickets_purchased), 0) AS remaining
            FROM events e
            LEFT JOIN ticket_sales ts ON e.event_id = ts.event_id
            WHERE e.event_id = %s
            GROUP BY e.capacity;
        """, (event_id,))
        availability = cursor.fetchone()
        if not availability or tickets > availability['remaining']:
            flash("Not enough tickets available.")
            return redirect(url_for('buytickets'))

        # Insert purchase
        cursor.execute("""
            INSERT INTO ticket_sales (customer_id, event_id, tickets_purchased)
            VALUES (%s, %s, %s);
        """, (customer_id, event_id, tickets))
        return redirect(url_for('home'))
