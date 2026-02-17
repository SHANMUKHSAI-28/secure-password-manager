# Secure Password Manager

A secure, elegant password manager with AES-256 encryption, built with Flask and MongoDB Atlas.

## Features
- **AES-256-GCM Encryption** for stored passwords
- **User Registration & Login** with hashed passwords
- **Security PIN** to protect password visibility
- **Credential Management** - Create, Read, Update, Delete
- **Password Generator** - Generate strong passwords
- **Audit Logging** - Track all actions
- **Admin Dashboard** - View all audit logs
- **MongoDB Atlas** - Cloud database, no local DB setup needed

## Quick Start

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure MongoDB Atlas
1. Go to [MongoDB Atlas](https://cloud.mongodb.com/) and create a free cluster
2. Get your connection string
3. Open the `.env` file and paste your MongoDB URL:
```
MONGODB_URL=mongodb+srv://youruser:yourpassword@yourcluster.mongodb.net/?retryWrites=true&w=majority
```

### 3. Run the App
```bash
python app.py
```
Or double-click `run_project.bat` on Windows.

### 4. Open in Browser
Go to **http://127.0.0.1:5000**

## Default Admin Account
- **Email:** admin@gmail.com
- **Password:** admin@123

## Project Structure
```
app.py              # Main application (Flask + MongoDB)
.env                # Configuration (MongoDB URL goes here)
requirements.txt    # Python dependencies
run_project.bat     # Windows run script
frontend/
  templates/        # HTML templates
  static/css/       # Stylesheets
```

## Tech Stack
- **Backend:** Flask (Python)
- **Database:** MongoDB Atlas
- **Encryption:** AES-256-GCM (cryptography library)
- **Auth:** Token-based + session-based
- **Frontend:** HTML/CSS/JavaScript

## Contributing

Contributions are welcome! Please submit a pull request or open an issue for any enhancements or bug fixes.

## License

This project is licensed under the MIT License. See the LICENSE file for details.