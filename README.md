# 🌦️ WeatherWise – Smart Weather & Travel Assistant

WeatherWise is a weather information and travel-planning web application that combines real-time weather updates, air-quality information, weather forecasts, outfit recommendations, event planning, and route-based weather insights.

The application uses a Python FastAPI backend, HTML templates, PostgreSQL for data storage, and external weather and mapping APIs.

## ✨ Features

- **Current Weather Updates** – Search for a city and view its current weather conditions.
- **Weather Details** – View temperature, weather description, humidity, wind speed, and atmospheric pressure.
- **Air Quality Information** – Retrieve air-pollution data and display an air-quality indicator.
- **Weekly Forecast** – Explore upcoming weather conditions and forecast details.
- **Outfit Recommendations** – Get clothing suggestions based on temperature, weather conditions, and wind speed.
- **Event-Based Weather Alerts** – Create calendar events with a destination and view the associated weather information.
- **Route Weather Updates** – Check weather conditions along a planned journey.
- **Route Planning** – Calculate routes between locations using HERE Maps services.
- **User Registration** – Create an account using a username, email, and password.
- **User Login and Logout** – Access the application through its authentication functionality.
- **Password Management** – Change an existing account password.
- **Feedback Submission** – Submit feedback through the application.
- **Settings Page** – Access account and application settings.

## 🛠️ Technology Stack

### Backend
- Python
- FastAPI
- Uvicorn
- SQLAlchemy
- PostgreSQL
- Psycopg2
- Requests
- Python-JOSE
- Passlib
- Python-dotenv

### Frontend
- HTML5
- CSS3
- JavaScript
- Jinja2 Templates

### External APIs
- **OpenWeatherMap API** – Current weather, forecasts, and air-pollution information.
- **HERE Maps API** – Location geocoding and route-related functionality.

## 📁 Project Structure

The repository contains the following main files and application pages:

```text
weather_wise/
│
├── main.py
├── database.py
├── models.py
├── user.py
├── signup.py
├── test_db.py
├── database1.sql
│
├── index.html
├── homepage.html
├── aboutus.html
├── login.html
├── signup.html
├── search.html
├── settings.html
├── event-alerts.html
├── route-updates.html
│
├── requirements.txt
├── structure.txt
└── README.md
```

The repository also contains supporting folders and files. The `structure.txt` file documents an application layout with an `app/` package and a `templates/` directory.

## 🚀 Getting Started

### Prerequisites

Install the following before running the project:

- Python 3.9 or later
- PostgreSQL
- pip
- Git
- OpenWeatherMap API key
- HERE Maps API key

### 1. Clone the Repository

```bash
git clone https://github.com/Durva9/weather_wise.git
cd weather_wise
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

The project dependencies include:

| Package | Purpose |
|---|---|
| FastAPI | Backend web framework |
| Uvicorn | ASGI server |
| SQLAlchemy | Database ORM |
| psycopg2-binary | PostgreSQL connectivity |
| Requests | External API requests |
| Jinja2 | HTML template rendering |
| python-dotenv | Environment variable management |
| python-jose | Token-related functionality |
| passlib | Password hashing support |

### 4. Configure PostgreSQL

Create a PostgreSQL database for the application:

```sql
CREATE DATABASE weather_app;
```

Configure a PostgreSQL user with the necessary database permissions.

The current source code contains database connection settings in its Python files. Update those settings to match your local PostgreSQL configuration.

The database setup uses PostgreSQL and SQLAlchemy, while some application operations use Psycopg2 directly.

### 5. Configure API Keys

WeatherWise uses external API credentials for weather and route functionality.

Create a `.env` file in the project directory:

```env
OPENWEATHER_API_KEY=your_openweathermap_api_key
HERE_API_KEY=your_here_maps_api_key
DATABASE_URL=your_postgresql_connection_string
```

Update the Python application to read these values from environment variables rather than keeping credentials directly in source code.

**Important security notice:** The current public repository contains hardcoded API credentials and database connection details. Rotate any exposed API keys and database passwords before using the application. Never commit real credentials or `.env` files to GitHub.

### 6. Run the Application

From the directory containing `main.py`, start the FastAPI server:

```bash
uvicorn main:app --reload
```

Open the application in your browser:

```text
http://127.0.0.1:8000
```

FastAPI also provides an interactive API documentation page:

```text
http://127.0.0.1:8000/docs
```

## 🌤️ How to Use

1. Start the application and open it in your browser.
2. Register a new account or log in.
3. Navigate to the weather dashboard.
4. Search for a city to retrieve its current weather.
5. Review temperature, humidity, wind, pressure, and air-quality information.
6. Explore the weekly weather forecast.
7. View outfit recommendations based on local weather conditions.
8. Open Event-Based Alerts to add an event and destination.
9. Use Route Updates to explore weather information for a journey.
10. Submit feedback or manage your account settings.

## 🔌 API Endpoints

The FastAPI backend includes the following routes.

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/signup` | Register a new user |
| POST | `/login` | Authenticate a user |
| POST | `/change-password` | Change account password |
| POST | `/logout` | Log out the current session |

### Weather Information

| Method | Endpoint | Description |
|---|---|---|
| GET | `/weather/{city}` | Retrieve current weather information |
| GET | `/forecast/{city}` | Retrieve forecast information |
| GET | `/outfit-recommendations/{city}` | Generate outfit recommendations |
| GET | `/get-weather?destination={city}` | Retrieve weather for an event destination |

### Events and Feedback

| Method | Endpoint | Description |
|---|---|---|
| POST | `/add-event` | Add a calendar event |
| GET | `/get-events` | Retrieve saved events |
| POST | `/submit-feedback` | Submit user feedback |

### Route and Travel Information

| Method | Endpoint | Description |
|---|---|---|
| GET | `/get-route` | Calculate a route between two cities |
| GET | `/get-route-weather` | Retrieve weather information associated with a route and date |

The route and weather endpoints use query parameters where required.

## 🗄️ Database

WeatherWise uses PostgreSQL to store application data.

The repository includes database-related files:

- `database.py` – SQLAlchemy database engine and session configuration.
- `models.py` – SQLAlchemy user model.
- `database1.sql` – SQL database script.
- `test_db.py` – Database testing support.

The application also creates and accesses an events table for storing event titles, destinations, and dates.

## 🔐 Security Considerations

- Keep API keys and database credentials in environment variables.
- Never expose database passwords in publicly accessible source code.
- Use secure password hashing and verify the authentication implementation.
- Restrict CORS origins instead of allowing every origin in production.
- Use secure session cookies and appropriate session expiration.
- Validate user inputs before processing database queries.
- Use HTTPS when deploying the application.
- Rotate credentials that have previously been committed to a public repository.

## ⚠️ Project Notes

- Weather information depends on the availability and configuration of the OpenWeatherMap API.
- Route functionality depends on valid HERE Maps API credentials.
- PostgreSQL must be configured before using database-backed functionality.
- The application contains both SQLAlchemy-based database configuration and direct Psycopg2 connections.
- Some configuration values are currently hardcoded and should be moved into environment variables before deployment.

## 🌱 Future Improvements

- Add interactive weather maps and visual forecast charts.
- Improve severe-weather notifications.
- Add location-based weather detection.
- Introduce saved cities and personalized weather dashboards.
- Improve route visualization and weather information along each route.
- Add automated tests for API endpoints and database operations.
- Implement stronger session security and production-ready configuration.
- Deploy the application with secure environment configuration.

ourney weather-ready! ☀️🌧️
