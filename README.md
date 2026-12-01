# Banking Transaction Management System

A web-based Banking Transaction Management System developed using Python Flask and SQLite. This project simulates basic banking operations through a simple and user-friendly web interface.

## Project Team

**Branch:** CSE-DS

| S. No. | Student Name | Enrollment Number |
|---|---|---|
| 1 | Saurabh Gupta | 0818CD241059 |
| 2 | Shree Sharma | 0818CD241060 |

## Features

- User Registration
- Secure User Login
- Dashboard with Account Balance
- Deposit Money
- Withdraw Money
- Transfer Money Between Registered Users
- Transaction History
- User Logout

## Technologies Used

- **Backend:** Python, Flask
- **Database:** SQLite
- **Frontend:** HTML, CSS
- **Security:** Werkzeug Password Hashing, Flask-WTF CSRF Protection

## Project Structure

```text
Banking-Transaction-Management-System/
│
├── app.py
├── database.py
├── requirements.txt
├── .gitignore
│
├── static/
│   └── style.css
│
└── templates/
    ├── dashboard.html
    ├── deposit.html
    ├── login.html
    ├── register.html
    ├── transfer.html
    └── withdraw.html
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Saurabhgupta320/Banking-Transaction-Management-System.git
```

### 2. Open the Project Folder

```bash
cd Banking-Transaction-Management-System
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python app.py
```

### 7. Open in Browser

```text
http://127.0.0.1:5000
```

## Database

The application uses SQLite to store:

- User information
- Account balances
- Transaction records

The database is initialized by the application.

## Project Purpose

This project was developed for educational purposes to understand web application development, database connectivity, user authentication and transaction management using Python Flask.

**Note:** This is an educational banking simulation. It is not connected to real banks and must not be used for real financial transactions.

## GitHub Repository

https://github.com/Saurabhgupta320/Banking-Transaction-Management-System
