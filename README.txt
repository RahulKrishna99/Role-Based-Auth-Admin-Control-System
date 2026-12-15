================================================================================
PYTHON & HTML AUTHENTICATION WEB APPLICATION (FLASK + SQLITE)
================================================================================

1. OVERVIEW
--------------------------------------------------------------------------------
A lightweight, self-contained authentication and user management web application
built with Python (Flask), SQLite, and HTML/CSS/JavaScript.

Key Features:
- Single-screen Login with explicit 4-Digit PIN or Strong Password selection.
- Real-time client-side & server-side credential restriction warnings.
- Role-based Registration (Normal User or Admin) with mandatory Admin approval.
- Forgot Password / PIN workflow requiring Admin approval before activation.
- Master Admin auto-setup for the very first registered account.
- Full-view Admin Control Panel:
  * Approve pending user registrations.
  * Approve or reject password/PIN reset requests.
  * Toggle user roles (Normal <-> Admin).
  * Create new user/admin logins directly.
  * Edit complete user details (Name, Phone, DOB, Username, Credential, Role, Status).
  * Export all user records to an Excel (.xlsx) spreadsheet.
- Persistent local storage via SQLite (users.db) + automatic JSON backup
  (users_local_backup.json) that survives all server restarts.
- Floating Appearance Switcher (persisted in browser localStorage):
  * Color Themes: Clean Daylight, Midnight Studio, OLED Pitch Black, Cyber Emerald.
  * Workspace Layouts: Split Side-by-Side, Centered Single Column.
- One-click Windows batch scripts to run, stop, and restart the server.


2. PROJECT FOLDER STRUCTURE
--------------------------------------------------------------------------------
Ensure your project folder is organized exactly as shown below:

Auth App Project 1/
├── app.py                      # Main Flask application & SQLite backend
├── README.txt                  # Project documentation & setup guide
├── run_app.bat                 # Windows script to install dependencies & start server
├── stop_app.bat                # Windows script to stop the server on port 5000
├── restart_app.bat             # Windows script to restart the server cleanly
├── users.db                    # Auto-created SQLite database (persistent)
├── users_local_backup.json     # Auto-synced readable JSON backup
└── templates/
    ├── base.html               # Base layout, theme variables & Appearance dock
    ├── login.html              # Login page (4-Digit PIN / Password selector)
    ├── register.html           # Account registration page with live rule checks
    ├── forgot_password.html    # Password/PIN reset request form
    ├── dashboard.html          # Normal user profile view
    ├── admin_dashboard.html    # Full-width Admin panel & user records table
    ├── admin_create_user.html  # Admin direct user/admin creation form
    └── edit_user.html          # Admin user record editor


3. PREREQUISITES & INSTALLATION
--------------------------------------------------------------------------------
- Operating System : Windows 10 / 11 (or any OS with Python 3.8+ for manual run)
- Python Version   : Python 3.8 or higher (ensure "Add Python to PATH" is checked)
- Required Packages: flask, openpyxl

Option A: Automatic Setup (Windows)
  Double-click "run_app.bat". It will automatically install Flask and OpenPyXL,
  open http://127.0.0.1:5000 in your default browser, and launch the server.

Option B: Manual Setup (Terminal / Command Prompt)
  1. Open a terminal inside the project folder.
  2. Install dependencies:
       pip install flask openpyxl
  3. Start the server:
       python app.py
  4. Open your browser and go to:
       http://127.0.0.1:5000


4. CREDENTIAL & SECURITY RULES
--------------------------------------------------------------------------------
Users must choose one of two security modes when registering, logging in, or
resetting credentials:

[Option 1] 4-Digit PIN Only
- Must be an exact 4-digit numeric code (0000 to 9999).
- Letters, spaces, and symbols are strictly restricted.

[Option 2] Strong Password
- Minimum 8 characters in length.
- Must contain at least:
  * 1 Uppercase letter (A-Z)
  * 1 Lowercase letter (a-z)
  * 1 Number (0-9)
  * 1 Special symbol (!@#$%^&*, etc.)


5. ADMIN APPROVAL & WORKFLOW GUIDE
--------------------------------------------------------------------------------
1. First-Time Master Admin Setup:
   - Open http://127.0.0.1:5000/register and register the first account.
   - Because the database is initially empty, this first account is automatically
     assigned the ADMIN role and APPROVED status so you can log in immediately.

2. Subsequent Registrations:
   - Any new Normal or Admin registration is placed in PENDING status.
   - An existing Admin must log in and click "Approve" in the Admin Panel before
     the new user can access their account.

3. Forgot Password / PIN Approval:
   - A user clicks "Forgot Password / PIN?" on the Login page, enters their
     username, and submits a new 4-Digit PIN or Strong Password.
   - Until an Admin approves the reset request in the Admin Panel, the user's
     OLD password/PIN remains active.
   - Once the Admin clicks "Approve" under the Reset Req column, the new
     credential immediately replaces the old one.


6. SERVER MANAGEMENT (.BAT SCRIPTS)
--------------------------------------------------------------------------------
- run_app.bat     : Installs missing packages, opens the browser, and starts Flask.
- stop_app.bat    : Finds the process listening on port 5000 and stops it cleanly.
- restart_app.bat : Stops any running instance on port 5000 and launches a fresh
                    server window.


7. TROUBLESHOOTING
--------------------------------------------------------------------------------
- Port 5000 Already in Use:
  Run "stop_app.bat" or "restart_app.bat" to terminate lingering Python processes.

- Cannot Log In After Registering:
  Verify that an Admin has approved your account in the Admin Control Panel, and
  ensure you selected the matching security option (4-Digit PIN vs. Password)
  on the Login screen.

- Security Notice:
  This application stores credentials in readable format so the Admin Panel can
  display active/requested credentials for local management and demonstration.
  Before deploying to a public internet server, change `app.secret_key` in
  `app.py` and enable one-way password hashing.
================================================================================