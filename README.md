🏋️‍♂️ FastAPI Fitness Studio Booking API

This project is a simple Booking API for a fictional fitness studio built using FastAPI. It supports user authentication, class creation, class booking, and viewing personal bookings using JWT-based authentication.

📦 Tech Stack

Language: Python

Framework: FastAPI

Authentication: JWT (OAuth2 Password Flow)

Database: SQLite (default, configurable)

🚀 Getting Started
1️⃣ Clone the Repository
git clone <your-repo-url>
cd fastapi_test

2️⃣ Create Virtual Environment (Recommended)
python -m venv venv
venv\Scripts\activate     # On Windows
source venv/bin/activate # On macOS/Linux

3️⃣ Install Dependencies
pip install -r requirements.txt

4️⃣ Run the Application
uvicorn main:app --reload


Server will start at:

http://127.0.0.1:8000


Interactive API docs:

Swagger UI: http://127.0.0.1:8000/docs

ReDoc: http://127.0.0.1:8000/redoc

🔐 Authentication Workflow
✨ Signup
curl -X POST "http://127.0.0.1:8000/signup" ^
-H "Content-Type: application/json" ^
-d "{\"name\":\"Jason Pereira\",\"email\":\"jason@example.com\",\"password\":\"password123\"}"

🔑 Login
curl -X POST "http://127.0.0.1:8000/login" ^
-H "Content-Type: application/x-www-form-urlencoded" ^
-d "username=jason@example.com&password=password123"


You will receive a JWT token like:

eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...


⚠️ Important: Copy this token and use it in the Authorization header for all protected endpoints.

🧘 Class Management
➕ Create a Class (Authenticated)
curl -X POST "http://127.0.0.1:8000/classes" ^
-H "Authorization: Bearer <YOUR_TOKEN>" ^
-H "Content-Type: application/json" ^
-d "{\"name\":\"Yoga Flow\",\"dateTime\":\"2025-06-15T10:00:00+05:30\",\"instructor\":\"John Doe\",\"availableSlots\":20}"

📋 Get All Classes
curl -X GET "http://127.0.0.1:8000/classes"

📆 Booking Flow
📝 Book a Class (Authenticated)
curl -X POST "http://127.0.0.1:8000/book" ^
-H "Authorization: Bearer <YOUR_TOKEN>" ^
-H "Content-Type: application/json" ^
-d "{\"class_id\":1,\"client_name\":\"Jason Pereira\",\"client_email\":\"jason@example.com\"}"

👀 View My Bookings (Authenticated)
curl -X GET "http://127.0.0.1:8000/bookings" ^
-H "Authorization: Bearer <YOUR_TOKEN>"

❌ Negative & Edge Case Tests
🚫 Unauthorized Access (Should Fail)
curl -X GET "http://127.0.0.1:8000/bookings"


Expected: 401 Unauthorized

⚠️ Overbooking Test (Repeat Until Slots Exhausted)
curl -X POST "http://127.0.0.1:8000/book" ^
-H "Authorization: Bearer <YOUR_TOKEN>" ^
-H "Content-Type: application/json" ^
-d "{\"class_id\":1,\"client_name\":\"Overflow\",\"client_email\":\"overflow@example.com\"}"


Expected: 400 Bad Request when no slots remain.

🧪 Testing Tips

Always signup → login → copy token → use token for protected routes.

Use /docs (Swagger UI) for faster manual testing.

Test booking until slots run out to verify overbooking protection.

Try accessing /bookings without a token to confirm security.

📂 Project Structure (Typical)
fastapi_test/
├── main.py
├── models.py
├── schemas.py
├── database.py
├── auth.py
├── requirements.txt
└── README.md

🔐 Security Notes

Passwords are hashed before storage.

JWT tokens are required for all booking and class creation routes.

Tokens expire automatically based on configured expiry time.
