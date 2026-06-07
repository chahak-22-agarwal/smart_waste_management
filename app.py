from flask import Flask, request, jsonify, render_template, send_from_directory, session, redirect
import os
from database import get_db
from datetime import datetime
from werkzeug.utils import secure_filename


# CONFIG
UPLOAD_FOLDER = "uploads"
ALLOWED_EXT = {'png','jpg','jpeg','webp'}
GOOGLE_MAPS_KEY = "AIzaSyCmT40XCCcm-ko0hXvkBbHwS9AOSvRhR0w"

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = "ecotrack_secret_key"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
from datetime import datetime

@app.context_processor
def inject_datetime():
    # inject 'datetime' into all templates so templates can call datetime.utcnow()
    return {'datetime': datetime}
@app.context_processor
def inject_user():
    db = get_db()

    username = session.get("user")

    points = 0

    if username:
        user = db.execute(
            "SELECT points FROM users WHERE username=?",
            (username,)
        ).fetchone()

        if user:
            points = user["points"]

    return {
        "user": username,
        "points": points
    }
# In-memory stores (demo). Replace with DB for production.
REPORTS = []
USERS = {}
BOOKINGS = []






@app.route('/admin/predict')
def admin_predict():

    db = get_db()

    available_trucks = db.execute("""
    SELECT *
    FROM trucks
    """).fetchall()

    return render_template(
        'admin_predict.html',
        maps_key=GOOGLE_MAPS_KEY,
        available_trucks=available_trucks
    )

@app.route('/admin')
def admin():

    if not session.get('user'):
        return redirect('/login')

    if session.get('role') != 'admin':
        return "Access Denied"

    db = get_db()

    total_users = db.execute(
        "SELECT COUNT(*) as count FROM users"
    ).fetchone()["count"]

    total_reports = db.execute(
        "SELECT COUNT(*) as count FROM reports"
    ).fetchone()["count"]

    total_admins = db.execute(
        "SELECT COUNT(*) as count FROM users WHERE role='admin'"
    ).fetchone()["count"]
    
    users = db.execute(
        "SELECT * FROM users"
    ).fetchall()
    reports = db.execute("""
    SELECT * FROM reports
    ORDER BY id DESC
    """).fetchall()
    bookings = db.execute(
    "SELECT * FROM bookings ORDER BY id DESC"
    ).fetchall()
    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_reports=total_reports,
        total_admins=total_admins,
        users=users,
        reports=reports,
        bookings=bookings
    )

@app.route('/approve_booking/<int:booking_id>')
def approve_booking(booking_id):

    db = get_db()

    db.execute(
        "UPDATE bookings SET status='Approved' WHERE id=?",
        (booking_id,)
    )

    db.commit()

    return redirect('/admin')
@app.route('/assign_booking_truck/<int:booking_id>')
def assign_booking_truck(booking_id):

    db = get_db()

    truck = db.execute("""
    SELECT *
    FROM trucks
    WHERE status='Available'
    LIMIT 1
    """).fetchone()

    if not truck:
        return "No Truck Available"

    db.execute("""
    UPDATE bookings
    SET status='Assigned'
    WHERE id=?
    """,
    (booking_id,)
    )

    db.execute("""
    UPDATE trucks
    SET status='Busy'
    WHERE id=?
    """,
    (truck["id"],)
    )

    db.commit()

    return redirect('/admin')

@app.route('/complete_booking/<int:booking_id>')
def complete_booking(booking_id):

    db = get_db()

    db.execute(
        "UPDATE bookings SET status='Completed' WHERE id=?",
        (booking_id,)
    )

    db.commit()

    return redirect('/admin')

@app.route('/approve_report/<int:report_id>')
def approve_report(report_id):

    if session.get('role') != 'admin':
        return "Access Denied"

    db = get_db()

    db.execute(
        "UPDATE reports SET status='Approved' WHERE id=?",
        (report_id,)
    )

    db.commit()

    return redirect('/admin')

@app.route('/assign_truck/<int:report_id>')
def assign_truck(report_id):

    if session.get('role') != 'admin':
        return "Access Denied"

    db = get_db()

    truck = db.execute("""
    SELECT * FROM trucks
    WHERE status='Available'
    LIMIT 1
    """).fetchone()

    if not truck:
        return "No Truck Available"

    db.execute("""
    UPDATE reports
    SET
        status='Assigned',
        assigned_truck=?,
        assigned_driver=?
    WHERE id=?
    """,
    (
        truck["truck_no"],
        truck["driver_name"],
        report_id
    ))

    db.execute("""
    UPDATE trucks
    SET status='Busy'
    WHERE id=?
    """,
    (truck["id"],))

    db.commit()

    return redirect('/admin')
@app.route('/complete_report/<int:report_id>')
def complete_report(report_id):

    if session.get('role') != 'admin':
        return "Access Denied"

    db = get_db()

    report = db.execute("""
    SELECT * FROM reports
    WHERE id=?
    """, (report_id,)).fetchone()

    db.execute("""
    UPDATE reports
    SET status='Completed'
    WHERE id=?
    """, (report_id,))

    db.execute("""
    UPDATE trucks
    SET status='Available'
    WHERE truck_no=?
    """,
    (report["assigned_truck"],))

    db.commit()

    return redirect('/admin')
@app.route('/api/report_status/<int:report_id>')
def report_status(report_id):

    db = get_db()

    report = db.execute(
        "SELECT * FROM reports WHERE id=?",
        (report_id,)
    ).fetchone()

    if not report:
        return jsonify({"success": False})

    return jsonify({
        "success": True,
        "status": report["status"],
        "truck": report["assigned_truck"],
        "driver": report["assigned_driver"]
    })

@app.route('/')
def index():

    user = session.get('user')

    points = 0

    if user:
        db = get_db()

        row = db.execute(
            "SELECT points FROM users WHERE username=?",
            (user,)
        ).fetchone()

        if row:
            points = row["points"]

    return render_template(
        'index.html',
        maps_key=GOOGLE_MAPS_KEY,
        user=user,
        points=points
    )

@app.route('/reporting')
def reporting():
    return render_template('reporting.html', maps_key=GOOGLE_MAPS_KEY)

@app.route('/rewards')
def rewards():
    return render_template('rewards.html')

@app.route('/shopping')
def shopping():
    return render_template('shopping.html')

@app.route('/tracking')
def tracking():

    db = get_db()

    trucks = db.execute("""
    SELECT *
    FROM reports
    WHERE status='Assigned'
    """).fetchall()

    return render_template(
        'tracking.html',
        trucks=trucks,
        maps_key=GOOGLE_MAPS_KEY
    )

@app.route('/prebook')
def prebook():
    return render_template('prebook.html')

@app.route('/education')
def education():
    return render_template('education.html')
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form.get('username')
        password = request.form.get('password')

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        ).fetchone()

        # New User
        if not user:

            db.execute(
                "INSERT INTO users(username,password,points,role) VALUES(?,?,?,?)",
                (username, password, 0, "citizen")
            )

            db.commit()

            user = db.execute(
                "SELECT * FROM users WHERE username=?",
                (username,)
            ).fetchone()

            session['user'] = username
            session['role'] = user['role']

            return redirect('/')

        # Existing User
        if user['password'] == password:

            session['user'] = username
            session['role'] = user['role']

            return redirect('/')

        return render_template(
            'login.html',
            error="Wrong Password"
        )

    return render_template('login.html')

@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')

@app.route('/signup')
def signup():
    return """
    <h1>Signup Page Coming Soon</h1>
    """

# Serve uploaded images
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Report endpoint
@app.route('/api/report', methods=['POST'])
def api_report():

    data = request.form

    user_id = session.get('user', 'anon')
    lat = float(data.get('lat', 0))
    lng = float(data.get('lng', 0))
    notes = data.get('notes', '')

    file = request.files.get('photo')
    filename = None

    if file:
        fn = secure_filename(file.filename)
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        filename = f"{user_id}_{timestamp}_{fn}"
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    db = get_db()

    cursor = db.execute("""
    INSERT INTO reports
    (
        user_id,
        lat,
        lng,
        notes,
        photo,
        status,
        created_at
    )
    VALUES (?,?,?,?,?,?,?)
    """,
    (
        user_id,
        lat,
        lng,
        notes,
        filename,
        "reported",
        datetime.utcnow().isoformat()
    ))

    db.commit()

    report_id = cursor.lastrowid

    report = {
        "id": report_id,
        "user_id": user_id,
        "lat": lat,
        "lng": lng,
        "notes": notes,
        "photo": filename,
        "status": "reported",
        "created_at": datetime.utcnow().isoformat()
    }

    db.execute(
        "UPDATE users SET points = points + 50 WHERE username=?",
        (user_id,)
    )

    db.commit()

    user = db.execute(
        "SELECT points FROM users WHERE username=?",
        (user_id,)
    ).fetchone()

    current_points = user["points"]

    return jsonify({
        "success": True,
        "report": report,
        "points": current_points
    })

# Dashboard data
@app.route('/api/dashboard', methods=['GET'])
def api_dashboard():
    return jsonify({"reports": REPORTS, "users": USERS, "bookings": BOOKINGS})



@app.route('/api/book_truck', methods=['POST'])
def api_book_truck():

    data = request.get_json() or {}

    print("BOOKING DATA =", data)

    db = get_db()

    db.execute("""
    INSERT INTO bookings
    (
        user_id,
        contact_name,
        phone,
        pickup_location,
        pickup_date,
        time_slot,
        waste_type,
        truck_size,
        special
    )
    VALUES (?,?,?,?,?,?,?,?,?)
    """,
    (
        session.get('user'),
        data.get('contact_name', ''),
        data.get('phone', ''),
        data.get('pickup_location', ''),
        data.get('pickup_date', ''),
        data.get('time_slot', ''),
        data.get('waste_type', ''),
        data.get('truck_size', ''),
        data.get('special', '')
    ))

    db.commit()

    return jsonify({
        "success": True
    })
# Complete education module
@app.route('/api/complete_module', methods=['POST'])
def api_complete_module():
    payload = request.get_json() or {}
    user_id = payload.get('user_id', 'anon')
    module = payload.get('module', 'generic')
    pts = int(payload.get('points', 10))
    USERS.setdefault(user_id, {"points": 0, "reports": []})
    USERS[user_id]["points"] += pts
    return jsonify({"success": True, "points": USERS[user_id]["points"], "module": module})

if __name__ == "__main__":
    app.run(debug=True)
