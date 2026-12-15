import io
import json
import os
import re
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from openpyxl import Workbook

app = Flask(__name__)
app.secret_key = 'replace_with_a_strong_secret_key'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "users.db")
BACKUP_JSON = os.path.join(BASE_DIR, "users_local_backup.json")

def sync_local_backup():
    """Saves all user records locally to a readable JSON file so data is always backed up."""
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, full_name, phone, dob, username, password, role, status,
                   registered_at, last_login, pending_password, reset_status
            FROM users
        ''')
        rows = cursor.fetchall()

    keys = [
        "id", "full_name", "phone", "dob", "username", "password",
        "role", "status", "registered_at", "last_login",
        "pending_password", "reset_status"
    ]
    data = [dict(zip(keys, r)) for r in rows]
    with open(BACKUP_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                dob TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL,
                registered_at TEXT NOT NULL,
                last_login TEXT,
                pending_password TEXT DEFAULT '',
                reset_status TEXT DEFAULT 'none'
            )
        ''')

        cursor.execute("PRAGMA table_info(users)")
        existing_cols = {row[1] for row in cursor.fetchall()}
        if "pending_password" not in existing_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN pending_password TEXT DEFAULT ''")
        if "reset_status" not in existing_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN reset_status TEXT DEFAULT 'none'")

        conn.commit()
    sync_local_backup()

def validate_credential(cred, auth_type):
    if auth_type == 'pin':
        if not re.fullmatch(r'\d{4}', cred):
            return False, "RESTRICTED: PIN must be an exact 4-digit number (0000–9999) with no letters or symbols."
        return True, ""
    else:
        missing = []
        if len(cred) < 8:
            missing.append("at least 8 characters")
        if not re.search(r'[A-Z]', cred):
            missing.append("1 Uppercase letter (A-Z)")
        if not re.search(r'[a-z]', cred):
            missing.append("1 Lowercase letter (a-z)")
        if not re.search(r'\d', cred):
            missing.append("1 Number (0-9)")
        if not re.search(r'[^A-Za-z0-9]', cred):
            missing.append("1 Symbol (!@#$%^&*)")

        if missing:
            return False, "RESTRICTED: Password is missing " + ", ".join(missing) + "."
        return True, ""

@app.route('/')
def home():
    if 'user_id' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        dob = request.form.get('dob', '').strip()
        username = request.form.get('username', '').strip()
        auth_type = request.form.get('auth_type', 'pin')
        password = request.form.get('password', '').strip()
        role = request.form.get('role', 'normal')

        if not all([full_name, phone, dob, username, password]):
            flash("WARNING: All fields are required.", "error")
            return redirect(url_for('register'))

        is_valid, warning_msg = validate_credential(password, auth_type)
        if not is_valid:
            flash(warning_msg, "error")
            return redirect(url_for('register'))

        registered_at = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")

        try:
            with sqlite3.connect(DB_NAME) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM users")
                user_count = cursor.fetchone()[0]

                if user_count == 0:
                    role = 'admin'
                    status = 'approved'
                    msg = "First account created as Master Admin (Auto-Approved). You may log in now."
                else:
                    status = 'pending'
                    msg = "Registration submitted! Waiting for Admin approval before you can log in."

                cursor.execute('''
                    INSERT INTO users (full_name, phone, dob, username, password, role, status, registered_at, last_login, pending_password, reset_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', 'none')
                ''', (full_name, phone, dob, username, password, role, status, registered_at, "Never logged in"))
                conn.commit()

            sync_local_backup()
            flash(msg, "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("WARNING: Username already exists. Choose a different username.", "error")
            return redirect(url_for('register'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        auth_type = request.form.get('auth_type', 'pin')
        password = request.form.get('password', '').strip()

        if auth_type == 'pin' and not re.fullmatch(r'\d{4}', password):
            flash("RESTRICTED: PIN must be an exact 4-digit number.", "error")
            return redirect(url_for('login'))

        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, full_name, username, password, role, status, reset_status FROM users WHERE username = ?",
                (username,)
            )
            user = cursor.fetchone()

            if user and user[3] == password:
                stored_is_pin = re.fullmatch(r'\d{4}', user[3]) is not None
                if auth_type == 'pin' and not stored_is_pin:
                    flash("WARNING: This account uses a Password, not a 4-Digit PIN.", "error")
                    return redirect(url_for('login'))
                if auth_type == 'password' and stored_is_pin:
                    flash("WARNING: This account uses a 4-Digit PIN, not a Password.", "error")
                    return redirect(url_for('login'))

                if user[5] != 'approved':
                    flash("ACCESS DENIED: Your account is currently PENDING admin approval.", "error")
                    return redirect(url_for('login'))

                login_time = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")
                cursor.execute("UPDATE users SET last_login = ? WHERE id = ?", (login_time, user[0]))
                conn.commit()
                sync_local_backup()

                session['user_id'] = user[0]
                session['full_name'] = user[1]
                session['username'] = user[2]
                session['role'] = user[4]

                if user[6] == 'pending':
                    flash("Note: Your new password/PIN reset request is still waiting for Admin approval. You logged in using your old credential.", "success")

                if user[4] == 'admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('dashboard'))
            else:
                flash("INVALID LOGIN: Incorrect username or password/PIN (or your new password reset is not yet approved by Admin).", "error")
                return redirect(url_for('login'))

    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        auth_type = request.form.get('auth_type', 'pin')
        new_password = request.form.get('new_password', '').strip()

        if not username or not new_password:
            flash("WARNING: Username and new Password/PIN are required.", "error")
            return redirect(url_for('forgot_password'))

        is_valid, warning_msg = validate_credential(new_password, auth_type)
        if not is_valid:
            flash(warning_msg, "error")
            return redirect(url_for('forgot_password'))

        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
            user = cursor.fetchone()

            if not user:
                flash("ERROR: Username not found in system.", "error")
                return redirect(url_for('forgot_password'))

            cursor.execute('''
                UPDATE users 
                SET pending_password = ?, reset_status = 'pending'
                WHERE id = ?
            ''', (new_password, user[0]))
            conn.commit()

        sync_local_backup()
        flash("Password/PIN reset request submitted! Admin must approve it before you can log in with the new credential.", "success")
        return redirect(url_for('login'))

    return render_template('forgot_password.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT full_name, phone, dob, username, role, registered_at, last_login, reset_status FROM users WHERE id = ?",
            (session['user_id'],)
        )
        user_data = cursor.fetchone()

    if not user_data:
        session.clear()
        return redirect(url_for('login'))

    return render_template('dashboard.html', user=user_data)

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash("Admin privileges required.", "error")
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, full_name, phone, dob, username, password, role, status,
                   registered_at, last_login, pending_password, reset_status
            FROM users
        ''')
        all_users = cursor.fetchall()

    return render_template('admin_dashboard.html', users=all_users)

@app.route('/admin/create_user', methods=['GET', 'POST'])
def admin_create_user():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash("Admin privileges required.", "error")
        return redirect(url_for('login'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip() or "Admin Created User"
        phone = request.form.get('phone', '').strip() or "N/A"
        dob = request.form.get('dob', '').strip() or "N/A"
        username = request.form.get('username', '').strip()
        auth_type = request.form.get('auth_type', 'pin')
        password = request.form.get('password', '').strip()
        role = request.form.get('role', 'normal')
        status = request.form.get('status', 'approved')

        if not username or not password:
            flash("WARNING: Username and Password/PIN are required.", "error")
            return redirect(url_for('admin_create_user'))

        is_valid, warning_msg = validate_credential(password, auth_type)
        if not is_valid:
            flash(warning_msg, "error")
            return redirect(url_for('admin_create_user'))

        registered_at = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")

        try:
            with sqlite3.connect(DB_NAME) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO users (full_name, phone, dob, username, password, role, status, registered_at, last_login, pending_password, reset_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', 'none')
                ''', (full_name, phone, dob, username, password, role, status, registered_at, "Never logged in"))
                conn.commit()

            sync_local_backup()
            flash(f"New {role.upper()} login '{username}' created and saved locally!", "success")
            return redirect(url_for('admin_dashboard'))
        except sqlite3.IntegrityError:
            flash("WARNING: Username already exists. Please choose another username.", "error")
            return redirect(url_for('admin_create_user'))

    return render_template('admin_create_user.html')

@app.route('/admin/approve/<int:user_id>')
def approve_user(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET status = 'approved' WHERE id = ?", (user_id,))
        conn.commit()
    sync_local_backup()
    flash("User account approved successfully.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/approve_reset/<int:user_id>')
def approve_reset(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT pending_password, reset_status FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if row and row[1] == 'pending' and row[0]:
            cursor.execute('''
                UPDATE users 
                SET password = ?, pending_password = '', reset_status = 'approved'
                WHERE id = ?
            ''', (row[0], user_id))
            conn.commit()
            sync_local_backup()
            flash("Password/PIN reset approved! User can now log in with their new credential.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject_reset/<int:user_id>')
def reject_reset(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET pending_password = '', reset_status = 'none' WHERE id = ?", (user_id,))
        conn.commit()
    sync_local_backup()
    flash("Password/PIN reset request rejected. Old credential remains active.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/toggle_role/<int:user_id>')
def toggle_role(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if row:
            new_role = 'normal' if row[0] == 'admin' else 'admin'
            cursor.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
            conn.commit()
            sync_local_backup()
            flash(f"Role changed to {new_role.upper()}.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/edit/<int:user_id>', methods=['GET', 'POST'])
def edit_user(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        if request.method == 'POST':
            full_name = request.form.get('full_name', '').strip()
            phone = request.form.get('phone', '').strip()
            dob = request.form.get('dob', '').strip()
            username = request.form.get('username', '').strip()
            auth_type = request.form.get('auth_type', 'password')
            password = request.form.get('password', '').strip()
            role = request.form.get('role', 'normal')
            status = request.form.get('status', 'pending')

            is_valid, warning_msg = validate_credential(password, auth_type)
            if not is_valid:
                flash(warning_msg, "error")
                return redirect(url_for('edit_user', user_id=user_id))

            try:
                cursor.execute('''
                    UPDATE users 
                    SET full_name = ?, phone = ?, dob = ?, username = ?, password = ?, role = ?, status = ?
                    WHERE id = ?
                ''', (full_name, phone, dob, username, password, role, status, user_id))
                conn.commit()
                sync_local_backup()
                flash("User details updated successfully.", "success")
                return redirect(url_for('admin_dashboard'))
            except sqlite3.IntegrityError:
                flash("WARNING: Username already taken by another user.", "error")
                return redirect(url_for('edit_user', user_id=user_id))

        cursor.execute(
            "SELECT id, full_name, phone, dob, username, password, role, status FROM users WHERE id = ?",
            (user_id,)
        )
        user = cursor.fetchone()

    if not user:
        flash("User not found.", "error")
        return redirect(url_for('admin_dashboard'))

    return render_template('edit_user.html', user=user)

@app.route('/admin/export_excel')
def export_excel():
    if session.get('role') != 'admin':
        flash("Admin privileges required.", "error")
        return redirect(url_for('login'))

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, full_name, phone, dob, username, password, role, status,
                   registered_at, last_login, reset_status, pending_password
            FROM users
        ''')
        users = cursor.fetchall()

    wb = Workbook()
    ws = wb.active
    ws.title = "Registered Users"

    headers = [
        "ID", "Full Name", "Phone", "Date of Birth", "Username",
        "Active Password/PIN", "Role", "Status", "Registered Time",
        "Last Login Time", "Reset Status", "Pending New Password/PIN"
    ]
    ws.append(headers)

    for u in users:
        ws.append(list(u))

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"users_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()
    app.run(host='127.0.0.1', port=5000, debug=True)