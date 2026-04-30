import os
from decimal import Decimal
import psycopg2
from flask import Flask, flash, redirect, render_template, request, session, url_for
from db import get_db

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", "uic-cs480-final-project")

def run_query(query, params=None, fetch="none"):
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                if fetch == "one": return cur.fetchone()
                if fetch == "all": return cur.fetchall()
                return None
    finally:
        conn.close()

def next_int_id(table_name, id_col):
    row = run_query(f"SELECT COALESCE(MAX({id_col}), 0) + 1 FROM {table_name}", fetch="one")
    return row[0]

def manager_required(): return "manager_ssn" in session
def client_required(): return "client_id" in session

def parse_dynamic_addresses():
    cities = request.form.getlist("address_city[]")
    streets = request.form.getlist("address_street[]")
    numbers = request.form.getlist("address_num[]")
    addresses = []
    for idx in range(max(len(cities), len(streets), len(numbers))):
        city = cities[idx].strip() if idx < len(cities) else ""
        street = streets[idx].strip() if idx < len(streets) else ""
        number = numbers[idx].strip() if idx < len(numbers) else ""
        if city or street or number:
            addresses.append({"city": city, "street": street, "number": number})
    return addresses

def parse_dynamic_cards():
    nums = request.form.getlist("card_num[]")
    billing_indexes = request.form.getlist("card_billing_idx[]")
    cards = []
    for idx in range(max(len(nums), len(billing_indexes))):
        num = nums[idx].strip() if idx < len(nums) else ""
        bill_idx = billing_indexes[idx].strip() if idx < len(billing_indexes) else ""
        if num or bill_idx:
            cards.append({"num": num, "billing_idx": bill_idx})
    return cards

def fetch_manager_context(report=None):
    hotels = run_query("SELECT hotel_id, name, city, st_name, addr_num FROM hotel ORDER BY hotel_id", fetch="all")
    rooms = run_query("SELECT hotel_id, room_num, num_windw, year_ren, type_access FROM room ORDER BY hotel_id, room_num", fetch="all")
    clients = run_query("SELECT client_id, name, email FROM client ORDER BY client_id", fetch="all")
    return {"hotels": hotels, "rooms": rooms, "clients": clients, "report": report}

def fetch_client_dashboard_data(extra=None):
    if not client_required(): return {}
    client_id = session["client_id"]
    profile = run_query("SELECT client_id, name, email FROM client WHERE client_id = %s", (client_id,), fetch="one")
    addresses = run_query("SELECT city, st_name, addr_num FROM client_address WHERE client_id = %s", (client_id,), fetch="all")
    cards = run_query("SELECT card_num, city, st_name, addr_num FROM creditcard WHERE client_id = %s", (client_id,), fetch="all")
    bookings = run_query("""
        SELECT b.book_id, h.name, b.hotel_id, b.room_num, b.start_dt, b.end_dt, b.day_price,
               ((b.end_dt - b.start_dt) + 1) * b.day_price AS total_cost
        FROM booking b JOIN hotel h ON h.hotel_id = b.hotel_id
        WHERE b.client_id = %s ORDER BY b.start_dt DESC
    """, (client_id,), fetch="all")
    data = {"profile": profile, "addresses": addresses, "cards": cards, "bookings": bookings}
    if extra: data.update(extra)
    return data

@app.route("/")
def home(): return render_template("index.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("home"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role")
        if role == "manager":
            ssn = request.form.get("ssn", "").strip()
            row = run_query("SELECT ssn, name FROM manager WHERE ssn = %s", (ssn,), fetch="one")
            if row:
                session.clear()
                session["manager_ssn"], session["manager_name"] = row[0], row[1]
                return redirect(url_for("manager_dashboard"))
        elif role == "client":
            email = request.form.get("email", "").strip()
            row = run_query("SELECT client_id, name FROM client WHERE email = %s", (email,), fetch="one")
            if row:
                session.clear()
                session["client_id"], session["client_name"] = row[0], row[1]
                return redirect(url_for("client_dashboard"))
        flash("Invalid credentials.", "error")
    return render_template("login.html")

@app.route("/register/manager", methods=["GET", "POST"])
def register_manager():
    if request.method == "POST":
        name, ssn, email = request.form.get("name").strip(), request.form.get("ssn").strip(), request.form.get("email").strip()
        try:
            run_query("INSERT INTO manager (ssn, name, email) VALUES (%s, %s, %s)", (ssn, name, email))
            flash("Manager registered.", "success")
            return redirect(url_for("login"))
        except Exception as e: flash(str(e), "error")
    return render_template("manager_register.html")

@app.route("/register/client", methods=["GET", "POST"])
def register_client():
    if request.method == "POST":
        name, email = request.form.get("name").strip(), request.form.get("email").strip()
        addrs = parse_dynamic_addresses()
        cards = parse_dynamic_cards()
        if not addrs or not cards:
            flash("At least one address and card required.", "error")
            return render_template("client_register.html")
        try:
            c_id = next_int_id("client", "client_id")
            run_query("INSERT INTO client (client_id, name, email) VALUES (%s, %s, %s)", (c_id, name, email))
            for a in addrs:
                run_query("INSERT INTO address (st_name, addr_num, city) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", (a['street'], a['number'], a['city']))
                run_query("INSERT INTO client_address (client_id, st_name, addr_num, city) VALUES (%s, %s, %s, %s)", (c_id, a['street'], a['number'], a['city']))
            for c in cards:
                idx = int(c['billing_idx']) - 1
                ba = addrs[idx]
                run_query("INSERT INTO creditcard (card_num, client_id, st_name, addr_num, city) VALUES (%s, %s, %s, %s, %s)", (c['num'], c_id, ba['street'], ba['number'], ba['city']))
            flash("Client registered.", "success")
            return redirect(url_for("login"))
        except Exception as e: flash(str(e), "error")
    return render_template("client_register.html")

@app.route("/manager")
def manager_dashboard():
    if not manager_required(): return redirect(url_for("login"))
    return render_template("manager_dashboard.html", **fetch_manager_context())

@app.route("/manager/hotel/add", methods=["POST"])
def manager_add_hotel():
    h_id, name = request.form.get("hotel_id"), request.form.get("name").strip()
    city, street, num = request.form.get("city").strip(), request.form.get("street").strip(), request.form.get("addr_num").strip()
    try:
        run_query("INSERT INTO address (st_name, addr_num, city) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", (street, num, city))
        run_query("INSERT INTO hotel (hotel_id, name, st_name, addr_num, city) VALUES (%s, %s, %s, %s, %s)", (h_id, name, street, num, city))
        flash("Hotel added.", "success")
    except Exception as e: flash(str(e), "error")
    return redirect(url_for("manager_dashboard"))

@app.route("/manager/hotel/update", methods=["POST"])
def manager_update_hotel():
    h_id, name = request.form.get("hotel_id"), request.form.get("name").strip()
    city, street, num = request.form.get("city").strip(), request.form.get("street").strip(), request.form.get("addr_num").strip()
    try:
        run_query("INSERT INTO address (st_name, addr_num, city) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", (street, num, city))
        run_query("UPDATE hotel SET name=%s, st_name=%s, addr_num=%s, city=%s WHERE hotel_id=%s", (name, street, num, city, h_id))
        flash("Hotel updated.", "success")
    except Exception as e: flash(str(e), "error")
    return redirect(url_for("manager_dashboard"))

@app.route("/manager/hotel/delete", methods=["POST"])
def manager_delete_hotel():
    h_id = request.form.get("hotel_id")
    run_query("DELETE FROM hotel WHERE hotel_id = %s", (h_id,))
    flash("Hotel deleted.", "success")
    return redirect(url_for("manager_dashboard"))

@app.route("/manager/room/add", methods=["POST"])
def manager_add_room():
    h_id, r_num, wind, yr, acc = request.form.get("hotel_id"), request.form.get("room_num"), request.form.get("num_windw"), request.form.get("year_ren"), request.form.get("type_access")
    try:
        run_query("INSERT INTO room (hotel_id, room_num, num_windw, year_ren, type_access) VALUES (%s, %s, %s, %s, %s)", (h_id, r_num, wind, yr, acc))
        flash("Room added.", "success")
    except Exception as e: flash(str(e), "error")
    return redirect(url_for("manager_dashboard"))

@app.route("/manager/room/delete", methods=["POST"])
def manager_delete_room():
    h_id, r_num = request.form.get("hotel_id"), request.form.get("room_num")
    run_query("DELETE FROM room WHERE hotel_id=%s AND room_num=%s", (h_id, r_num))
    flash("Room deleted.", "success")
    return redirect(url_for("manager_dashboard"))

@app.route("/manager/client/delete", methods=["POST"])
# def manager_delete_client():
#     c_id = request.form.get("client_id")
#     run_query("DELETE FROM client WHERE client_id = %s", (c_id,))
#     flash("Client removed.", "success")
#     return redirect(url_for("manager_dashboard"))
def manager_delete_client():
    c_id = request.form.get("client_id")
    try:
        run_query("DELETE FROM review WHERE client_id = %s", (c_id,))
        run_query("DELETE FROM booking WHERE client_id = %s", (c_id,))
        run_query("DELETE FROM creditcard WHERE client_id = %s", (c_id,))
        run_query("DELETE FROM client_address WHERE client_id = %s", (c_id,))
        run_query("DELETE FROM client WHERE client_id = %s", (c_id,))
        flash("Client removed.", "success")
    except Exception as e:
        flash(str(e), "error")
    return redirect(url_for("manager_dashboard"))

@app.route("/manager/report/top-k", methods=["POST"])
def manager_report_top_k():
    k = request.form.get("k", type=int)
    rows = run_query("SELECT c.name, c.email, COUNT(b.book_id) FROM client c JOIN booking b ON b.client_id = c.client_id GROUP BY c.client_id, c.name, c.email ORDER BY 3 DESC LIMIT %s", (k,), fetch="all")
    report = {"title": f"Top-{k} Clients", "headers": ["Name", "Email", "Bookings"], "rows": rows}
    return render_template("manager_dashboard.html", **fetch_manager_context(report=report))

@app.route("/manager/report/rooms-bookings", methods=["POST"])
def manager_report_rooms_bookings():
    # NO OUTER JOIN: Using JOIN instead of LEFT JOIN
    rows = run_query("SELECT h.name, r.hotel_id, r.room_num, COUNT(b.book_id) FROM room r JOIN hotel h ON h.hotel_id = r.hotel_id JOIN booking b ON b.hotel_id = r.hotel_id AND b.room_num = r.room_num GROUP BY h.name, r.hotel_id, r.room_num", fetch="all")
    report = {"title": "Rooms with Bookings", "headers": ["Hotel", "ID", "Room", "Bookings"], "rows": rows}
    return render_template("manager_dashboard.html", **fetch_manager_context(report=report))

@app.route("/manager/report/hotel-stats", methods=["POST"])
def manager_report_hotel_stats():
    # NO OUTER JOIN
    rows = run_query("SELECT h.name, COUNT(b.book_id), ROUND(AVG(rev.rating), 2) FROM hotel h JOIN booking b ON b.hotel_id = h.hotel_id JOIN review rev ON rev.hotel_id = h.hotel_id GROUP BY h.name", fetch="all")
    report = {"title": "Hotel Stats", "headers": ["Hotel", "Bookings", "Avg Rating"], "rows": rows}
    return render_template("manager_dashboard.html", **fetch_manager_context(report=report))

@app.route("/manager/report/city-clients", methods=["POST"])
def manager_report_city_clients():
    c1, c2 = request.form.get("c1"), request.form.get("c2")
    rows = run_query("SELECT DISTINCT c.name, c.email FROM client c JOIN client_address ca ON ca.client_id = c.client_id JOIN booking b ON b.client_id = c.client_id JOIN hotel h ON h.hotel_id = b.hotel_id WHERE ca.city = %s AND h.city = %s", (c1, c2), fetch="all")
    report = {"title": f"Clients {c1} -> {c2}", "headers": ["Name", "Email"], "rows": rows}
    return render_template("manager_dashboard.html", **fetch_manager_context(report=report))

@app.route("/manager/report/problematic-chicago", methods=["POST"])
def manager_report_problematic_chicago():
    rows = run_query("""
        SELECT h.name FROM hotel h JOIN booking b ON b.hotel_id = h.hotel_id JOIN client c ON c.client_id = b.client_id
        WHERE h.city = 'Chicago' AND NOT EXISTS (SELECT 1 FROM client_address ca WHERE ca.client_id = c.client_id AND ca.city = 'Chicago')
        GROUP BY h.hotel_id, h.name HAVING AVG((SELECT AVG(rating) FROM review WHERE hotel_id = h.hotel_id)) < 2 AND COUNT(DISTINCT c.client_id) >= 2
    """, fetch="all")
    report = {"title": "Problematic Chicago Hotels", "headers": ["Hotel Name"], "rows": rows}
    return render_template("manager_dashboard.html", **fetch_manager_context(report=report))

@app.route("/manager/report/client-spend", methods=["POST"])
def manager_report_client_spend():
    # NO OUTER JOIN
    rows = run_query("SELECT c.name, SUM(((b.end_dt - b.start_dt) + 1) * b.day_price) FROM client c JOIN booking b ON b.client_id = c.client_id GROUP BY c.name ORDER BY 2 DESC", fetch="all")
    report = {"title": "Client Total Spent", "headers": ["Client", "Total Spent"], "rows": rows}
    return render_template("manager_dashboard.html", **fetch_manager_context(report=report))

@app.route("/client")
def client_dashboard():
    if not client_required(): return redirect(url_for("login"))
    return render_template("client_dashboard.html", **fetch_client_dashboard_data())

@app.route("/client/update", methods=["POST"])
def client_update_profile():
    c_id = session["client_id"]
    name = request.form.get("name").strip()
    addrs, cards = parse_dynamic_addresses(), parse_dynamic_cards()
    if not addrs or not cards: flash("Minimum 1 address/card.", "error"); return redirect(url_for("client_dashboard"))
    try:
        run_query("UPDATE client SET name=%s WHERE client_id=%s", (name, c_id))
        run_query("DELETE FROM creditcard WHERE client_id=%s", (c_id,))
        run_query("DELETE FROM client_address WHERE client_id=%s", (c_id,))
        for a in addrs:
            run_query("INSERT INTO address (st_name, addr_num, city) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", (a['street'], a['number'], a['city']))
            run_query("INSERT INTO client_address (client_id, st_name, addr_num, city) VALUES (%s, %s, %s, %s)", (c_id, a['street'], a['number'], a['city']))
        for c in cards:
            ba = addrs[int(c['billing_idx'])-1]
            run_query("INSERT INTO creditcard (card_num, client_id, st_name, addr_num, city) VALUES (%s, %s, %s, %s, %s)", (c['num'], c_id, ba['street'], ba['number'], ba['city']))
        flash("Profile updated.", "success")
    except Exception as e: flash(str(e), "error")
    return redirect(url_for("client_dashboard"))

@app.route("/client/search", methods=["POST"])
def client_search_rooms():
    start, end = request.form.get("start_dt"), request.form.get("end_dt")
    rows = run_query("SELECT h.name, r.hotel_id, r.room_num FROM room r JOIN hotel h ON h.hotel_id = r.hotel_id WHERE NOT EXISTS (SELECT 1 FROM booking b WHERE b.hotel_id = r.hotel_id AND b.room_num = r.room_num AND daterange(b.start_dt, b.end_dt, '[]') && daterange(%s, %s, '[]')) ORDER BY 1, 3", (start, end), fetch="all")
    return render_template("client_dashboard.html", **fetch_client_dashboard_data({"search_rows": rows, "search_start": start, "search_end": end}))

@app.route("/client/book/manual", methods=["POST"])
def client_manual_book():
    c_id, h_id, r_num, start, end, price = session["client_id"], request.form.get("hotel_id"), request.form.get("room_num"), request.form.get("start_dt"), request.form.get("end_dt"), request.form.get("day_price")
    try:
        b_id = next_int_id("booking", "book_id")
        run_query("INSERT INTO booking (book_id, start_dt, end_dt, day_price, client_id, hotel_id, room_num) VALUES (%s, %s, %s, %s, %s, %s, %s)", (b_id, start, end, price, c_id, h_id, r_num))
        flash("Booked!", "success")
    except Exception as e: flash(str(e), "error")
    return redirect(url_for("client_dashboard"))

@app.route("/client/book/auto", methods=["POST"])
def client_auto_book():
    c_id, h_id, start, end, price = session["client_id"], request.form.get("hotel_id"), request.form.get("start_dt"), request.form.get("end_dt"), request.form.get("day_price")
    room = run_query("SELECT room_num FROM room r WHERE hotel_id=%s AND NOT EXISTS (SELECT 1 FROM booking b WHERE b.hotel_id=r.hotel_id AND b.room_num=r.room_num AND daterange(b.start_dt, b.end_dt, '[]') && daterange(%s, %s, '[]')) LIMIT 1", (h_id, start, end), fetch="one")
    if room:
        b_id = next_int_id("booking", "book_id")
        run_query("INSERT INTO booking (book_id, start_dt, end_dt, day_price, client_id, hotel_id, room_num) VALUES (%s,%s,%s,%s,%s,%s,%s)", (b_id, start, end, price, c_id, h_id, room[0]))
        flash(f"Booked Room {room[0]}!", "success")
    else:
        alts = run_query("SELECT DISTINCT h.hotel_id, h.name FROM hotel h JOIN room r ON h.hotel_id=r.hotel_id WHERE NOT EXISTS (SELECT 1 FROM booking b WHERE b.hotel_id=r.hotel_id AND b.room_num=r.room_num AND daterange(b.start_dt, b.end_dt, '[]') && daterange(%s,%s,'[]'))", (start, end), fetch="all")
        flash("No vacancy. See alternatives below.", "info")
        return render_template("client_dashboard.html", **fetch_client_dashboard_data({"auto_suggestions": alts}))
    return redirect(url_for("client_dashboard"))

@app.route("/client/review", methods=["POST"])
def client_submit_review():
    c_id, h_id, msg, rat = session["client_id"], request.form.get("hotel_id"), request.form.get("message"), request.form.get("rating")
    stayed = run_query("SELECT 1 FROM booking WHERE client_id=%s AND hotel_id=%s AND end_dt < CURRENT_DATE LIMIT 1", (c_id, h_id), fetch="one")
    if not stayed: flash("Stay required for review.", "error"); return redirect(url_for("client_dashboard"))
    try:
        r_id = next_int_id("review", "review_id")
        run_query("INSERT INTO review (hotel_id, review_id, message, rating, client_id) VALUES (%s,%s,%s,%s,%s)", (h_id, r_id, msg, rat, c_id))
        flash("Review saved.", "success")
    except Exception as e: flash(str(e), "error")
    return redirect(url_for("client_dashboard"))

if __name__ == "__main__":
    app.run(debug=True)