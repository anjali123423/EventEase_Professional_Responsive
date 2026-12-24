# EventEase – Smart Event Booking System

A full-stack event booking project built with Python Flask, SQLite, HTML, CSS and JavaScript.
It includes user registration/login, event browsing, booking records, digital ticket codes and an admin dashboard.

## Requirements
- Windows 10/11
- Python 3.10 or newer
- Internet connection only for Google Fonts (the app itself runs locally)

## Run on Windows
1. Extract `EventEase.zip`.
2. Open the extracted `EventEase` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create a virtual environment:
   `py -m venv venv`
5. Activate it:
   `venv\Scripts\activate`
6. Install packages:
   `py -m pip install -r requirements.txt`
7. Start the website:
   `py app.py`
8. Open this address in Chrome:
   `http://127.0.0.1:5000`

The SQLite database file `eventease.db` is created automatically on first run.

## Admin login
- Email: `admin@eventease.com`
- Password: `Admin@123`

## User login
Create a new account using the Register page. You can then book events and view tickets in My Bookings.

## Included functionality
- User registration and secure password hashing
- User and admin login sessions
- Event listing and event detail pages
- Event booking with quantity (1–10)
- Booking history and unique ticket code
- Admin event creation and deletion
- Admin booking and user overview
- Responsive cream + purple UI

## Important project notes
- Payment is represented as a booking confirmation flow; no real money is charged.
- Ticket codes are unique booking references, not scannable QR codes in this version.
- This is a local academic project starter. Before public deployment, set a strong `SECRET_KEY`, add CSRF protection, validation/rate limiting, HTTPS, backups and a production database.
