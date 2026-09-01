Smart Pantry Management System

A web application to help users manage food and grocery items stored in their pantry. It tracks quantities, expiry dates, low stock alerts, a shopping list, and consumption history.

Features

User registration, login, and code based password reset via email
Add, edit, delete, and search pantry items
Automatic detection of low stock, expiring soon, and expired items
Shopping list with a one click add all low stock items button
Consumption logging, using an item automatically reduces its stock
Dashboard with stats, monthly expenditure, and recent activity
Custom Admin Panel, built specifically for this project, separate from Django's default admin
Feedback system for users to submit messages, visible to admins in the Admin Panel

Admin Panel

This project includes a custom built Admin Panel at the URL admin-panel, instead of using Django's default admin interface. It gives a full overview across all users, including:

Dashboard with live stats: total users, total pantry items, low stock, expiring soon, expired, shopping list items, and feedback messages
Users, view all registered users
Pantry Items, view all pantry items across every user
Shopping Lists, view all shopping list entries across every user
Consumption Logs, view usage history across every user
Feedback, view messages submitted by users

Only staff or admin accounts can access this panel.

Tech Stack

Backend: Python, Django
Database: MySQL
Frontend: HTML, CSS, JavaScript using Django templates

Setup Instructions

1. Clone this repository

git clone your repository link
cd smart pantry

2. Create and activate a virtual environment

python -m venv myenv

Windows: myenv\Scripts\activate
Mac or Linux: source myenv/bin/activate

3. Install dependencies

pip install -r requirements.txt

4. Set up the MySQL database

In your MySQL command line, run:

CREATE DATABASE pantry_db;
CREATE USER 'pantry_user'@'localhost' IDENTIFIED BY 'your_password_here';
GRANT ALL PRIVILEGES ON pantry_db.* TO 'pantry_user'@'localhost';
FLUSH PRIVILEGES;

Then update the DATABASES section and the EMAIL_HOST_USER and EMAIL_HOST_PASSWORD values in pantry_project/settings.py with your own values.

5. Run migrations

python manage.py migrate

6. Create an admin account

python manage.py createsuperuser

7. Start the server

python manage.py runserver

Visit http://127.0.0.1:8000/ in your browser. The custom Admin Panel is at http://127.0.0.1:8000/admin-panel/ (staff account required). Django's default admin panel is still available separately at http://127.0.0.1:8000/admin/

Notes

This project requires a Gmail App Password, not your regular password, for the password reset and contact form emails to work. See Google Account, Security, App Passwords.
The myenv virtual environment folder is intentionally not included in this repository. Step 2 above recreates it.
