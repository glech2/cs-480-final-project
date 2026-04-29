# import os
# from decimal import Decimal

# import psycopg2
# from flask import Flask, flash, redirect, render_template, request, session, url_for

# from db import get_db

# app = Flask(__name__)
# app.secret_key = os.getenv("FLASK_SECRET", "dev-secret-change-me")


# def run_query(query, params=None, fetch="none"):
#     conn = get_db()
#     try:
#         with conn:
#             with conn.cursor() as cur:
#                 cur.execute(query, params or ())
#                 if fetch == "one":
#                     return cur.fetchone()
#                 if fetch == "all":
#                     return cur.fetchall()
#                 return None
#     finally:
#         conn.close()


# def next_int_id(table_name, id_col):
#     row = run_query(f"SELECT COALESCE(MAX({id_col}), 0) + 1 FROM {table_name}", fetch="one")
#     return row[0]


# def manager_required():
#     return "manager_ssn" in session


# def client_required():
#     return "client_id" in session


# def parse_dynamic_addresses():
#     cities = request.form.getlist("address_city[]")
#     streets = request.form.getlist("address_street[]")
#     numbers = request.form.getlist("address_num[]")

#     addresses = []
#     for idx in range(max(len(cities), len(streets), len(numbers))):
#         city = cities[idx].strip() if idx < len(cities) else ""
#         street = streets[idx].strip() if idx < len(streets) else ""
#         number = numbers[idx].strip() if idx < len(numbers) else ""
#         if city or street or number:
#             addresses.append({"city": city, "street": street, "number": number})
#     return addresses


# def parse_dynamic_cards():
#     nums = request.form.getlist("card_num[]")
#     billing_indexes = request.form.getlist("card_billing_idx[]")
#     cards = []
#     for idx in range(max(len(nums), len(billing_indexes))):
#         num = nums[idx].strip() if idx < len(nums) else ""
#         bill_idx = billing_indexes[idx].strip() if idx < len(billing_indexes) else ""
#         if num or bill_idx:
#             cards.append({"num": num, "billing_idx": bill_idx})
#     return cards


# def fetch_manager_context(report=None):
#     hotels = run_query(
#         """
#         SELECT h.hotel_id, h.name, a.city, a.st_name, a.addr_num
#         FROM hotel h
#         JOIN address a ON a.address_id = h.address_id
#         ORDER BY h.hotel_id
#         """,
#         fetch="all",
#     )
#     rooms = run_query(
#         "SELECT hotel_id, room_num, num_windw, year_ren, type_access FROM Room ORDER BY hotel_id, room_num",
#         fetch="all",
#     )
#     clients = run_query("SELECT client_id, name, email FROM Client ORDER BY client_id", fetch="all")
#     return {"hotels": hotels, "rooms": rooms, "clients": clients, "report": report}


# def fetch_client_dashboard_data(extra=None):
#     if not client_required():
#         return {}
#     client_id = session["client_id"]
#     profile = run_query(
#         "SELECT client_id, name, email FROM Client WHERE client_id = %s",
#         (client_id,),
#         fetch="one",
#     )
#     addresses = run_query(
#         """
#         SELECT a.address_id, a.city, a.st_name, a.addr_num
#         FROM client_address ca
#         JOIN address a ON a.address_id = ca.address_id
#         WHERE ca.client_id = %s
#         ORDER BY a.address_id
#         """,
#         (client_id,),
#         fetch="all",
#     )
#     cards = run_query(
#         """
#         SELECT cc.card_num, cc.billing_address_id, a.city, a.st_name, a.addr_num
#         FROM credit_card cc
#         JOIN address a ON a.address_id = cc.billing_address_id
#         WHERE cc.client_id = %s
#         ORDER BY cc.card_num
#         """,
#         (client_id,),
#         fetch="all",
#     )
#     bookings = run_query(
#         """
#         SELECT b.book_id, h.name, b.hotel_id, b.room_num, b.start_dt, b.end_dt, b.day_price,
#                ((b.end_dt - b.start_dt) + 1) * b.day_price AS total_cost
#         FROM booking b
#         JOIN hotel h ON h.hotel_id = b.hotel_id
#         WHERE b.client_id = %s
#         ORDER BY b.start_dt DESC
#         """,
#         (client_id,),
#         fetch="all",
#     )
#     data = {"profile": profile, "addresses": addresses, "cards": cards, "bookings": bookings}
#     if extra:
#         data.update(extra)
#     return data


# @app.route("/")
# def home():
#     return render_template("index.html")


# @app.route("/logout")
# def logout():
#     session.clear()
#     flash("Logged out.", "info")
#     return redirect(url_for("home"))

# # @app.route('/test_db')
# # def test_db():
# #     conn = get_db()
# #     cur = conn.cursor()
# #     cur.execute("SELECT current_database();")
# #     db = cur.fetchone()
# #     return f"Connected to: {db}"

# @app.route('/test_clients')
# def test_clients():
#     conn = get_db()
#     cur = conn.cursor()
#     cur.execute("SELECT * FROM client LIMIT 5;")
#     rows = cur.fetchall()
#     return str(rows)


# @app.route("/login", methods=["GET", "POST"])
# def login():
#     if request.method == "POST":
#         role = request.form.get("role", "")
#         if role == "manager":
#             ssn = request.form.get("ssn", "").strip()
#             row = run_query("SELECT ssn, name FROM manager WHERE ssn = %s", (ssn,), fetch="one")
#             if row:
#                 session.clear()
#                 session["manager_ssn"] = row[0]
#                 session["manager_name"] = row[1]
#                 return redirect(url_for("manager_dashboard"))
#             flash("Invalid manager SSN.", "error")
#         elif role == "client":
#             email = request.form.get("email", "").strip()
#             row = run_query("SELECT client_id, name FROM client WHERE email = %s", (email,), fetch="one")
#             if row:
#                 session.clear()
#                 session["client_id"] = row[0]
#                 session["client_name"] = row[1]
#                 return redirect(url_for("client_dashboard"))
#             flash("No client found for that email.", "error")
#     return render_template("login.html")


# @app.route("/register/manager", methods=["GET", "POST"])
# def register_manager():
#     if request.method == "POST":
#         name = request.form.get("name", "").strip()
#         ssn = request.form.get("ssn", "").strip()
#         email = request.form.get("email", "").strip()
#         try:
#             run_query(
#                 "INSERT INTO manager (ssn, name, email) VALUES (%s, %s, %s)",
#                 (ssn, name, email),
#             )
#             flash("Manager registration complete. You can now log in.", "success")
#             return redirect(url_for("login"))
#         except psycopg2.Error as exc:
#             flash(f"Could not register manager: {exc.pgerror or str(exc)}", "error")
#     return render_template("manager_register.html")


# @app.route("/register/client", methods=["GET", "POST"])
# def register_client():
#     if request.method == "POST":
#         name = request.form.get("name", "").strip()
#         email = request.form.get("email", "").strip()
#         addresses = parse_dynamic_addresses()
#         cards = parse_dynamic_cards()

#         if len(addresses) < 1 or len(cards) < 1:
#             flash("Client must include at least one address and one credit card.", "error")
#             return render_template("client_register.html")

#         conn = get_db()
#         try:
#             with conn:
#                 with conn.cursor() as cur:
#                     cur.execute("SELECT COALESCE(MAX(client_id), 0) + 1 FROM client")
#                     client_id = cur.fetchone()[0]
#                     cur.execute(
#                         "INSERT INTO client (client_id, name, email) VALUES (%s, %s, %s)",
#                         (client_id, name, email),
#                     )

#                     address_ids = []
#                     for addr in addresses:
#                         cur.execute("SELECT COALESCE(MAX(address_id), 0) + 1 FROM address")
#                         addr_id = cur.fetchone()[0]
#                         cur.execute(
#                             "INSERT INTO address (address_id, city, st_name, addr_num) VALUES (%s, %s, %s, %s)",
#                             (addr_id, addr["city"], addr["street"], addr["number"]),
#                         )
#                         cur.execute(
#                             "INSERT INTO client_address (client_id, address_id) VALUES (%s, %s)",
#                             (client_id, addr_id),
#                         )
#                         address_ids.append(addr_id)

#                     for card in cards:
#                         if not card["num"] or not card["billing_idx"].isdigit():
#                             raise ValueError("Every card needs number and billing address index.")
#                         idx = int(card["billing_idx"]) - 1
#                         if idx < 0 or idx >= len(address_ids):
#                             raise ValueError("Card billing index out of range.")
#                         cur.execute(
#                             "INSERT INTO credit_card (card_num, client_id, billing_address_id) VALUES (%s, %s, %s)",
#                             (card["num"], client_id, address_ids[idx]),
#                         )

#             flash("Client registration complete. You can now log in.", "success")
#             return redirect(url_for("login"))
#         except (psycopg2.Error, ValueError) as exc:
#             conn.rollback()
#             msg = exc.pgerror if isinstance(exc, psycopg2.Error) else str(exc)
#             flash(f"Could not register client: {msg}", "error")
#         finally:
#             conn.close()
#     return render_template("client_register.html")


# @app.route("/manager")
# def manager_dashboard():
#     if not manager_required():
#         return redirect(url_for("login"))
#     return render_template("manager_dashboard.html", **fetch_manager_context())


# @app.route("/manager/hotel/add", methods=["POST"])
# def manager_add_hotel():
#     if not manager_required():
#         return redirect(url_for("login"))
#     hotel_id = request.form.get("hotel_id", type=int)
#     name = request.form.get("name", "").strip()
#     city = request.form.get("city", "").strip()
#     street = request.form.get("street", "").strip()
#     addr_num = request.form.get("addr_num", "").strip()
#     try:
#         address_id = next_int_id("Address", "address_id")
#         run_query(
#             "INSERT INTO address (address_id, city, st_name, addr_num) VALUES (%s, %s, %s, %s)",
#             (address_id, city, street, addr_num),
#         )
#         run_query(
#             "INSERT INTO hotel (hotel_id, name, address_id) VALUES (%s, %s, %s)",
#             (hotel_id, name, address_id),
#         )
#         flash("Hotel added.", "success")
#     except psycopg2.Error as exc:
#         flash(f"Could not add hotel: {exc.pgerror or str(exc)}", "error")
#     return redirect(url_for("manager_dashboard"))


# @app.route("/manager/hotel/update", methods=["POST"])
# def manager_update_hotel():
#     if not manager_required():
#         return redirect(url_for("login"))
#     hotel_id = request.form.get("hotel_id", type=int)
#     name = request.form.get("name", "").strip()
#     city = request.form.get("city", "").strip()
#     street = request.form.get("street", "").strip()
#     addr_num = request.form.get("addr_num", "").strip()
#     conn = get_db()
#     try:
#         with conn:
#             with conn.cursor() as cur:
#                 cur.execute("SELECT address_id FROM hotel WHERE hotel_id = %s", (hotel_id,))
#                 row = cur.fetchone()
#                 if not row:
#                     flash("Hotel not found.", "error")
#                     return redirect(url_for("manager_dashboard"))
#                 address_id = row[0]
#                 cur.execute("UPDATE hotel SET name = %s WHERE hotel_id = %s", (name, hotel_id))
#                 cur.execute(
#                     "UPDATE address SET city = %s, st_name = %s, addr_num = %s WHERE address_id = %s",
#                     (city, street, addr_num, address_id),
#                 )
#         flash("Hotel updated.", "success")
#     except psycopg2.Error as exc:
#         conn.rollback()
#         flash(f"Could not update hotel: {exc.pgerror or str(exc)}", "error")
#     finally:
#         conn.close()
#     return redirect(url_for("manager_dashboard"))


# @app.route("/manager/hotel/delete", methods=["POST"])
# def manager_delete_hotel():
#     if not manager_required():
#         return redirect(url_for("login"))
#     hotel_id = request.form.get("hotel_id", type=int)
#     try:
#         run_query("DELETE FROM hotel WHERE hotel_id = %s", (hotel_id,))
#         flash("Hotel deleted.", "success")
#     except psycopg2.Error as exc:
#         flash(f"Could not delete hotel: {exc.pgerror or str(exc)}", "error")
#     return redirect(url_for("manager_dashboard"))


# @app.route("/manager/room/add", methods=["POST"])
# def manager_add_room():
#     if not manager_required():
#         return redirect(url_for("login"))
#     hotel_id = request.form.get("hotel_id", type=int)
#     room_num = request.form.get("room_num", type=int)
#     num_windw = request.form.get("num_windw", type=int)
#     year_ren = request.form.get("year_ren", type=int)
#     type_access = request.form.get("type_access", "").strip()
#     try:
#         run_query(
#             """
#             INSERT INTO room (hotel_id, room_num, num_windw, year_ren, type_access)
#             VALUES (%s, %s, %s, %s, %s)
#             """,
#             (hotel_id, room_num, num_windw, year_ren, type_access),
#         )
#         flash("Room added.", "success")
#     except psycopg2.Error as exc:
#         flash(f"Could not add room: {exc.pgerror or str(exc)}", "error")
#     return redirect(url_for("manager_dashboard"))


# @app.route("/manager/room/delete", methods=["POST"])
# def manager_delete_room():
#     if not manager_required():
#         return redirect(url_for("login"))
#     hotel_id = request.form.get("hotel_id", type=int)
#     room_num = request.form.get("room_num", type=int)
#     try:
#         run_query("DELETE FROM room WHERE hotel_id = %s AND room_num = %s", (hotel_id, room_num))
#         flash("Room deleted.", "success")
#     except psycopg2.Error as exc:
#         flash(f"Could not delete room: {exc.pgerror or str(exc)}", "error")
#     return redirect(url_for("manager_dashboard"))


# @app.route("/manager/client/delete", methods=["POST"])
# def manager_delete_client():
#     if not manager_required():
#         return redirect(url_for("login"))
#     client_id = request.form.get("client_id", type=int)
#     conn = get_db()
#     try:
#         with conn:
#             with conn.cursor() as cur:
#                 cur.execute("DELETE FROM review WHERE client_id = %s", (client_id,))
#                 cur.execute("DELETE FROM booking WHERE client_id = %s", (client_id,))
#                 cur.execute("DELETE FROM credit_card WHERE client_id = %s", (client_id,))
#                 cur.execute("DELETE FROM client_address WHERE client_id = %s", (client_id,))
#                 cur.execute("DELETE FROM client WHERE client_id = %s", (client_id,))
#         flash("Client removed.", "success")
#     except psycopg2.Error as exc:
#         conn.rollback()
#         flash(f"Could not delete client: {exc.pgerror or str(exc)}", "error")
#     finally:
#         conn.close()
#     return redirect(url_for("manager_dashboard"))


# @app.route("/manager/report/top-k", methods=["POST"])
# def manager_report_top_k():
#     if not manager_required():
#         return redirect(url_for("login"))
#     k = request.form.get("k", type=int)
#     rows = run_query(
#         """
#         SELECT c.name, c.email, COUNT(b.book_id) AS booking_count
#         FROM client c
#         JOIN booking b ON b.client_id = c.client_id
#         GROUP BY c.client_id, c.name, c.email
#         ORDER BY booking_count DESC, c.name
#         LIMIT %s
#         """,
#         (k,),
#         fetch="all",
#     )
#     report = {"title": f"Top-{k} Clients by Bookings", "headers": ["Name", "Email", "Bookings"], "rows": rows}
#     return render_template("manager_dashboard.html", **fetch_manager_context(report=report))


# @app.route("/manager/report/rooms-bookings", methods=["POST"])
# def manager_report_rooms_bookings():
#     if not manager_required():
#         return redirect(url_for("login"))
#     rows = run_query(
#         """
#         SELECT h.name, r.hotel_id, r.room_num, COUNT(b.book_id) AS booking_count
#         FROM room r
#         JOIN hotel h ON h.hotel_id = r.hotel_id
#         LEFT JOIN booking b ON b.hotel_id = r.hotel_id AND b.room_num = r.room_num
#         GROUP BY h.name, r.hotel_id, r.room_num
#         ORDER BY r.hotel_id, r.room_num
#         """,
#         fetch="all",
#     )
#     report = {"title": "All Rooms with Booking Counts", "headers": ["Hotel", "Hotel ID", "Room", "Bookings"], "rows": rows}
#     return render_template("manager_dashboard.html", **fetch_manager_context(report=report))


# @app.route("/manager/report/hotel-stats", methods=["POST"])
# def manager_report_hotel_stats():
#     if not manager_required():
#         return redirect(url_for("login"))
#     rows = run_query(
#         """
#         SELECT h.name,
#                COUNT(b.book_id) AS total_bookings,
#                ROUND(AVG(r.rating)::numeric, 2) AS avg_rating
#         FROM hotel h
#         LEFT JOIN booking b ON b.hotel_id = h.hotel_id
#         LEFT JOIN review r ON r.hotel_id = h.hotel_id
#         GROUP BY h.hotel_id, h.name
#         ORDER BY h.name
#         """,
#         fetch="all",
#     )
#     report = {"title": "Per-Hotel Booking and Rating Stats", "headers": ["Hotel", "Total Bookings", "Average Rating"], "rows": rows}
#     return render_template("manager_dashboard.html", **fetch_manager_context(report=report))


# @app.route("/manager/report/city-clients", methods=["POST"])
# def manager_report_city_clients():
#     if not manager_required():
#         return redirect(url_for("login"))
#     c1 = request.form.get("c1", "").strip()
#     c2 = request.form.get("c2", "").strip()
#     rows = run_query(
#         """
#         SELECT DISTINCT c.name, c.email
#         FROM client c
#         JOIN client_address ca ON ca.client_id = c.client_id
#         JOIN address a1 ON a1.address_id = ca.address_id
#         JOIN booking b ON b.client_id = c.client_id
#         JOIN hotel h ON h.hotel_id = b.hotel_id
#         JOIN address a2 ON a2.address_id = h.address_id
#         WHERE a1.city = %s AND a2.city = %s
#         ORDER BY c.name
#         """,
#         (c1, c2),
#         fetch="all",
#     )
#     report = {
#         "title": f"Clients with address in {c1} and bookings in {c2}",
#         "headers": ["Name", "Email"],
#         "rows": rows,
#     }
#     return render_template("manager_dashboard.html", **fetch_manager_context(report=report))


# @app.route("/manager/report/problematic-chicago", methods=["POST"])
# def manager_report_problematic_chicago():
#     if not manager_required():
#         return redirect(url_for("login"))
#     rows = run_query(
#         """
#         SELECT h.name
#         FROM hotel h
#         JOIN address ha ON ha.address_id = h.address_id
#         JOIN booking b ON b.hotel_id = h.hotel_id
#         JOIN client c ON c.client_id = b.client_id
#         WHERE ha.city = 'Chicago'
#           AND NOT EXISTS (
#               SELECT 1
#               FROM client_address ca
#               JOIN address a ON a.address_id = ca.address_id
#               WHERE ca.client_id = c.client_id AND a.city = 'Chicago'
#           )
#         GROUP BY h.hotel_id, h.name
#         HAVING COALESCE(AVG((
#             SELECT AVG(r2.rating) FROM review r2 WHERE r2.hotel_id = h.hotel_id
#         )), 0) < 2
#            AND COUNT(DISTINCT c.client_id) >= 2
#         ORDER BY h.name
#         """,
#         fetch="all",
#     )
#     report = {"title": "Problematic Chicago Hotels", "headers": ["Hotel Name"], "rows": rows}
#     return render_template("manager_dashboard.html", **fetch_manager_context(report=report))


# @app.route("/manager/report/client-spend", methods=["POST"])
# def manager_report_client_spend():
#     if not manager_required():
#         return redirect(url_for("login"))
#     rows = run_query(
#         """
#         SELECT c.name, COALESCE(SUM(((b.end_dt - b.start_dt) + 1) * b.day_price), 0) AS total_spent
#         FROM client c
#         LEFT JOIN booking b ON b.client_id = c.client_id
#         GROUP BY c.client_id, c.name
#         ORDER BY total_spent DESC, c.name
#         """,
#         fetch="all",
#     )
#     report = {"title": "Total Amount Spent Per Client", "headers": ["Client", "Total Spent"], "rows": rows}
#     return render_template("manager_dashboard.html", **fetch_manager_context(report=report))


# @app.route("/client")
# def client_dashboard():
#     if not client_required():
#         return redirect(url_for("login"))
#     return render_template("client_dashboard.html", **fetch_client_dashboard_data())


# @app.route("/client/update", methods=["POST"])
# def client_update_profile():
#     if not client_required():
#         return redirect(url_for("login"))
#     client_id = session["client_id"]
#     name = request.form.get("name", "").strip()
#     addresses = parse_dynamic_addresses()
#     cards = parse_dynamic_cards()
#     if len(addresses) < 1 or len(cards) < 1:
#         flash("Profile must keep at least one address and one card.", "error")
#         return redirect(url_for("client_dashboard"))

#     conn = get_db()
#     try:
#         with conn:
#             with conn.cursor() as cur:
#                 cur.execute("UPDATE client SET name = %s WHERE client_id = %s", (name, client_id))
#                 cur.execute("DELETE FROM credit_card WHERE client_id = %s", (client_id,))
#                 cur.execute("DELETE FROM client_address WHERE client_id = %s", (client_id,))

#                 address_ids = []
#                 for addr in addresses:
#                     cur.execute("SELECT COALESCE(MAX(address_id), 0) + 1 FROM address")
#                     addr_id = cur.fetchone()[0]
#                     cur.execute(
#                         "INSERT INTO address (address_id, city, st_name, addr_num) VALUES (%s, %s, %s, %s)",
#                         (addr_id, addr["city"], addr["street"], addr["number"]),
#                     )
#                     cur.execute(
#                         "INSERT INTO client_address (client_id, address_id) VALUES (%s, %s)",
#                         (client_id, addr_id),
#                     )
#                     address_ids.append(addr_id)

#                 for card in cards:
#                     if not card["num"] or not card["billing_idx"].isdigit():
#                         raise ValueError("Every card needs number and billing address index.")
#                     idx = int(card["billing_idx"]) - 1
#                     if idx < 0 or idx >= len(address_ids):
#                         raise ValueError("Card billing index out of range.")
#                     cur.execute(
#                         "INSERT INTO credit_card (card_num, client_id, billing_address_id) VALUES (%s, %s, %s)",
#                         (card["num"], client_id, address_ids[idx]),
#                     )
#         flash("Profile updated.", "success")
#     except (psycopg2.Error, ValueError) as exc:
#         conn.rollback()
#         msg = exc.pgerror if isinstance(exc, psycopg2.Error) else str(exc)
#         flash(f"Could not update profile: {msg}", "error")
#     finally:
#         conn.close()
#     return redirect(url_for("client_dashboard"))


# @app.route("/client/search", methods=["POST"])
# def client_search_rooms():
#     if not client_required():
#         return redirect(url_for("login"))
#     start_dt = request.form.get("start_dt")
#     end_dt = request.form.get("end_dt")
#     rows = run_query(
#         """
#         SELECT h.name, r.hotel_id, r.room_num
#         FROM room r
#         JOIN hotel h ON h.hotel_id = r.hotel_id
#         WHERE NOT EXISTS (
#             SELECT 1
#             FROM booking b
#             WHERE b.hotel_id = r.hotel_id
#               AND b.room_num = r.room_num
#               AND daterange(b.start_dt, b.end_dt, '[]') && daterange(%s, %s, '[]')
#         )
#         ORDER BY h.name, r.room_num
#         """,
#         (start_dt, end_dt),
#         fetch="all",
#     )
#     extra = {"search_rows": rows, "search_start": start_dt, "search_end": end_dt}
#     return render_template("client_dashboard.html", **fetch_client_dashboard_data(extra))


# def room_is_available(hotel_id, room_num, start_dt, end_dt):
#     row = run_query(
#         """
#         SELECT 1
#         FROM room r
#         WHERE r.hotel_id = %s AND r.room_num = %s
#           AND NOT EXISTS (
#               SELECT 1 FROM booking b
#               WHERE b.hotel_id = r.hotel_id
#                 AND b.room_num = r.room_num
#                 AND daterange(b.start_dt, b.end_dt, '[]') && daterange(%s, %s, '[]')
#           )
#         """,
#         (hotel_id, room_num, start_dt, end_dt),
#         fetch="one",
#     )
#     return row is not None


# @app.route("/client/book/manual", methods=["POST"])
# def client_manual_book():
#     if not client_required():
#         return redirect(url_for("login"))
#     client_id = session["client_id"]
#     hotel_id = request.form.get("hotel_id", type=int)
#     room_num = request.form.get("room_num", type=int)
#     start_dt = request.form.get("start_dt")
#     end_dt = request.form.get("end_dt")
#     day_price = Decimal(request.form.get("day_price", "0"))

#     if not room_is_available(hotel_id, room_num, start_dt, end_dt):
#         flash("Room is not available in that date range.", "error")
#         return redirect(url_for("client_dashboard"))
#     try:
#         book_id = next_int_id("Booking", "book_id")
#         run_query(
#             """
#             INSERT INTO booking (book_id, start_dt, end_dt, day_price, client_id, hotel_id, room_num)
#             VALUES (%s, %s, %s, %s, %s, %s, %s)
#             """,
#             (book_id, start_dt, end_dt, day_price, client_id, hotel_id, room_num),
#         )
#         flash(f"Booking created with id {book_id}.", "success")
#     except psycopg2.Error as exc:
#         flash(f"Could not create booking: {exc.pgerror or str(exc)}", "error")
#     return redirect(url_for("client_dashboard"))


# @app.route("/client/book/auto", methods=["POST"])
# def client_auto_book():
#     if not client_required():
#         return redirect(url_for("login"))
#     client_id = session["client_id"]
#     hotel_id = request.form.get("hotel_id", type=int)
#     start_dt = request.form.get("start_dt")
#     end_dt = request.form.get("end_dt")
#     day_price = Decimal(request.form.get("day_price", "0"))

#     available_room = run_query(
#         """
#         SELECT r.room_num
#         FROM room r
#         WHERE r.hotel_id = %s
#           AND NOT EXISTS (
#               SELECT 1
#               FROM booking b
#               WHERE b.hotel_id = r.hotel_id
#                 AND b.room_num = r.room_num
#                 AND daterange(b.start_dt, b.end_dt, '[]') && daterange(%s, %s, '[]')
#           )
#         ORDER BY r.room_num
#         LIMIT 1
#         """,
#         (hotel_id, start_dt, end_dt),
#         fetch="one",
#     )

#     if available_room:
#         try:
#             book_id = next_int_id("Booking", "book_id")
#             run_query(
#                 """
#                 INSERT INTO booking (book_id, start_dt, end_dt, day_price, client_id, hotel_id, room_num)
#                 VALUES (%s, %s, %s, %s, %s, %s, %s)
#                 """,
#                 (book_id, start_dt, end_dt, day_price, client_id, hotel_id, available_room[0]),
#             )
#             flash(
#                 f"Auto-booked room {available_room[0]} in hotel {hotel_id} for {start_dt} to {end_dt}.",
#                 "success",
#             )
#             return redirect(url_for("client_dashboard"))
#         except psycopg2.Error as exc:
#             flash(f"Could not auto-book room: {exc.pgerror or str(exc)}", "error")
#             return redirect(url_for("client_dashboard"))

#     suggestions = run_query(
#         """
#         SELECT DISTINCT h.hotel_id, h.name
#         FROM hotel h
#         JOIN room r ON r.hotel_id = h.hotel_id
#         WHERE NOT EXISTS (
#             SELECT 1
#             FROM booking b
#             WHERE b.hotel_id = r.hotel_id
#               AND b.room_num = r.room_num
#               AND daterange(b.start_dt, b.end_dt, '[]') && daterange(%s, %s, '[]')
#         )
#         ORDER BY h.name
#         """,
#         (start_dt, end_dt),
#         fetch="all",
#     )
#     extra = {"auto_suggestions": suggestions}
#     flash("No room available in selected hotel. Suggested alternative hotels are listed below.", "info")
#     return render_template("client_dashboard.html", **fetch_client_dashboard_data(extra))


# @app.route("/client/review", methods=["POST"])
# def client_submit_review():
#     if not client_required():
#         return redirect(url_for("login"))
#     client_id = session["client_id"]
#     hotel_id = request.form.get("hotel_id", type=int)
#     message = request.form.get("message", "").strip()
#     rating = request.form.get("rating", type=int)

#     if rating is None or rating < 0 or rating > 10:
#         flash("Rating must be an integer between 0 and 10.", "error")
#         return redirect(url_for("client_dashboard"))

#     stayed = run_query(
#         """
#         SELECT 1
#         FROM booking
#         WHERE client_id = %s
#           AND hotel_id = %s
#           AND end_dt < CURRENT_DATE
#         LIMIT 1
#         """,
#         (client_id, hotel_id),
#         fetch="one",
#     )
#     if not stayed:
#         flash("You can only review hotels where you have already completed a stay.", "error")
#         return redirect(url_for("client_dashboard"))

#     try:
#         row = run_query(
#             "SELECT COALESCE(MAX(review_id), 0) + 1 FROM review WHERE hotel_id = %s",
#             (hotel_id,),
#             fetch="one",
#         )
#         review_id = row[0]
#         run_query(
#             "INSERT INTO review (hotel_id, review_id, message, rating, client_id) VALUES (%s, %s, %s, %s, %s)",
#             (hotel_id, review_id, message, rating, client_id),
#         )
#         flash("Review submitted.", "success")
#     except psycopg2.Error as exc:
#         flash(f"Could not submit review: {exc.pgerror or str(exc)}", "error")
#     return redirect(url_for("client_dashboard"))


# if __name__ == "__main__":
#     app.run(debug=True)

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
def manager_delete_client():
    c_id = request.form.get("client_id")
    run_query("DELETE FROM client WHERE client_id = %s", (c_id,))
    flash("Client removed.", "success")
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