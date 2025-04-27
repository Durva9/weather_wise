from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import psycopg2
import requests
import os
from datetime import datetime, timedelta
from fastapi.responses import JSONResponse
from math import radians, sin, cos, sqrt, atan2

app = FastAPI()

# Store active sessions (in production, use a proper session store)
active_sessions = {}

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Jinja2 templates setup
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Your OpenWeatherMap API key
OPENWEATHER_API_KEY = "4e93c0a371f20757c20fe6dce70e56aa"  # 🔁 Replace with your actual API key

# HERE Maps API key
HERE_API_KEY = "mwc07oTtYANC5La-v9ukJikmsazz7BVDB59UZdmjZ8I"

# HTML Pages
pages = [
    "index", "aboutus", "event-alerts", "homepage", "login",
    "route-updates", "search", "settings", "signup"
]

# Dynamically serve HTML pages
for page in pages:
    @app.get(f"/{page}", response_class=HTMLResponse)
    async def serve_page(request: Request, page_name=page):
        try:
            return templates.TemplateResponse(f"{page_name}.html", {"request": request})
        except Exception:
            raise HTTPException(status_code=404, detail=f"Template '{page_name}.html' not found")

# Root
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# Signup route
@app.post("/signup")
async def signup(username: str = Form(...), email: str = Form(...), password: str = Form(...), confirm_password: str = Form(...)):
    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    try:
        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Create users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cur.execute("SELECT * FROM users WHERE username = %s OR email = %s", (username, email))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username or email already exists")

        cur.execute(
            "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
            (username, email, password)
        )

        conn.commit()
        cur.close()
        conn.close()

        return {"message": f"User {username} signed up successfully"}

    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Login route
@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    try:
        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Check if user exists
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        
        if not user:
            raise HTTPException(status_code=400, detail="Incorrect username or password")
        
        # Verify password
        if password != user[3]:  # Assuming password is at index 3
            raise HTTPException(status_code=400, detail="Incorrect username or password")

        # Create a session
        session_id = os.urandom(16).hex()
        active_sessions[session_id] = username

        # Return success response with session ID
        response = JSONResponse(content={"message": "Login successful", "username": username})
        response.set_cookie(key="session_id", value=session_id, httponly=True)
        return response

    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

# Helper function to get current user
def get_current_user(request: Request):
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in active_sessions:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return active_sessions[session_id]

# Change password route
@app.post("/change-password")
async def change_password(request: Request, old_password: str = Form(...), new_password: str = Form(...), confirm_password: str = Form(...)):
    if new_password != confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match")

    try:
        # Get current user from session
        current_username = get_current_user(request)

        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Get the current user's password
        cur.execute("SELECT password FROM users WHERE username = %s", (current_username,))
        result = cur.fetchone()
        
        if not result:
            raise HTTPException(status_code=400, detail="User not found")
        
        current_password = result[0]
        
        if old_password != current_password:
            raise HTTPException(status_code=400, detail="Current password is incorrect")

        # Update the password
        cur.execute(
            "UPDATE users SET password = %s WHERE username = %s",
            (new_password, current_username)
        )

        conn.commit()
        return {"message": "Password changed successfully"}

    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

# ✅ Real-time weather nowcast using OpenWeatherMap
@app.get("/weather/{city}")
def get_weather(city: str):
    try:
        # Get weather data
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"
        response = requests.get(url)

        if response.status_code != 200:
            raise HTTPException(status_code=404, detail="City not found in OpenWeatherMap")

        data = response.json()
        city_name = data["name"]
        temperature = data["main"]["temp"]
        description = data["weather"][0]["description"]
        humidity = data["main"]["humidity"]
        wind_speed = data["wind"]["speed"]
        pressure = data["main"]["pressure"]

        # Get air pollution data
        lat = data["coord"]["lat"]
        lon = data["coord"]["lon"]
        air_pollution_url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}"
        air_pollution_response = requests.get(air_pollution_url)
        
        aqi = None
        aqi_description = None
        if air_pollution_response.status_code == 200:
            air_data = air_pollution_response.json()
            original_aqi = air_data["list"][0]["main"]["aqi"]
            
            # Convert 1-5 scale to 1-100 scale
            aqi_scale = {
                1: (1, 20),    # Good
                2: (21, 40),   # Fair
                3: (41, 60),   # Moderate
                4: (61, 80),   # Poor
                5: (81, 100)   # Very Poor
            }
            
            # Get the range for the original AQI
            aqi_range = aqi_scale.get(original_aqi, (1, 20))
            # Use the midpoint of the range
            aqi = (aqi_range[0] + aqi_range[1]) // 2
            
            # AQI descriptions for 1-100 scale
            aqi_descriptions = {
                (1, 20): "Excellent",
                (21, 40): "Good",
                (41, 60): "Moderate",
                (61, 80): "Poor",
                (81, 100): "Very Poor"
            }
            
            # Find the appropriate description
            for range_, desc in aqi_descriptions.items():
                if range_[0] <= aqi <= range_[1]:
                    aqi_description = desc
                    break
            else:
                aqi_description = "Unknown"

        # Optional: Save to DB
        try:
            conn = psycopg2.connect(
                dbname='weather_db',
                user='weatherwise',
                password='ROOT',
                host='localhost',
                port='5432'
            )
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS weather (
                    id SERIAL PRIMARY KEY,
                    city VARCHAR(100),
                    temperature FLOAT,
                    description TEXT,
                    humidity FLOAT,
                    wind_speed FLOAT,
                    pressure FLOAT,
                    aqi INTEGER,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cur.execute(
                "INSERT INTO weather (city, temperature, description, humidity, wind_speed, pressure, aqi) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (city_name, temperature, description, humidity, wind_speed, pressure, aqi)
            )
            conn.commit()
            cur.close()
            conn.close()
        except Exception as db_error:
            print("Database error (not fatal):", db_error)

        return {
            "city": city_name,
            "temperature": temperature,
            "description": description,
            "humidity": humidity,
            "wind_speed": wind_speed,
            "pressure": pressure,
            "aqi": aqi,
            "aqi_description": aqi_description
        }

    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=f"API error: {str(e)}")

# ✅ Weather forecast using OpenWeatherMap
@app.get("/forecast/{city}")
def get_forecast(city: str):
    try:
        url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"
        response = requests.get(url)

        if response.status_code != 200:
            raise HTTPException(status_code=404, detail="City not found in OpenWeatherMap")

        data = response.json()
        forecast_list = []
        
        # Get forecasts for different times of the day
        time_slots = ["06:00:00", "09:00:00", "12:00:00", "15:00:00", "18:00:00", "21:00:00", "00:00:00"]
        current_date = None
        day_count = 0
        
        # Group forecasts by date
        forecasts_by_date = {}
        for item in data["list"]:
            date = item["dt_txt"].split()[0]
            if date not in forecasts_by_date:
                forecasts_by_date[date] = []
            forecasts_by_date[date].append(item)
        
        # Process each day's forecasts
        for date, day_forecasts in forecasts_by_date.items():
            if day_count >= 7:
                break
                
            # Get the most significant weather condition for the day
            # This could be the most severe or most common condition
            weather_counts = {}
            for forecast in day_forecasts:
                condition = forecast["weather"][0]["description"]
                weather_counts[condition] = weather_counts.get(condition, 0) + 1
            
            # Get the most common weather condition
            most_common_weather = max(weather_counts.items(), key=lambda x: x[1])[0]
            
            # Get temperature and other data from the middle of the day (12:00 or closest)
            mid_day_forecast = next(
                (f for f in day_forecasts if f["dt_txt"].endswith("12:00:00")),
                day_forecasts[len(day_forecasts) // 2]  # fallback to middle forecast
            )
            
            forecast_list.append({
                "date": date,
                "temperature": mid_day_forecast["main"]["temp"],
                "description": most_common_weather,
                "humidity": mid_day_forecast["main"]["humidity"],
                "wind_speed": mid_day_forecast["wind"]["speed"],
                "min_temp": min(f["main"]["temp"] for f in day_forecasts),
                "max_temp": max(f["main"]["temp"] for f in day_forecasts)
            })
            
            day_count += 1

        # If we have less than 7 days, add forecasts using different time slots
        while len(forecast_list) < 7:
            last_forecast = forecast_list[-1]
            last_date = datetime.strptime(last_forecast["date"], "%Y-%m-%d")
            next_date = (last_date + timedelta(days=1)).strftime("%Y-%m-%d")
            
            # Use a different time slot for each additional day
            time_slot = time_slots[len(forecast_list) % len(time_slots)]
            matching_forecast = next(
                (f for f in data["list"] if f["dt_txt"].endswith(time_slot)),
                data["list"][-1]  # fallback to last available forecast
            )
            
            forecast_list.append({
                "date": next_date,
                "temperature": matching_forecast["main"]["temp"],
                "description": matching_forecast["weather"][0]["description"],
                "humidity": matching_forecast["main"]["humidity"],
                "wind_speed": matching_forecast["wind"]["speed"],
                "min_temp": matching_forecast["main"]["temp_min"],
                "max_temp": matching_forecast["main"]["temp_max"]
            })

        return {
            "city": data["city"]["name"],
            "forecast": forecast_list[:7]  # Ensure we only return 7 days
        }

    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=f"API error: {str(e)}")

# Outfit recommendations based on weather conditions
@app.get("/outfit-recommendations/{city}")
def get_outfit_recommendations(city: str):
    try:
        # Get weather data
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"
        response = requests.get(url)
        data = response.json()

        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail=data.get('message', 'Weather data not available'))

        temperature = data['main']['temp']
        weather_condition = data['weather'][0]['main'].lower()
        wind_speed = data['wind']['speed']

        # Determine outfit recommendations based on temperature and weather conditions
        outfit_recommendations = {
            'temperature': temperature,
            'weather_condition': weather_condition,
            'recommendations': []
        }

        # Temperature-based recommendations
        if temperature < 0:
            outfit_recommendations['recommendations'].extend([
                'Heavy winter coat',
                'Thermal underwear',
                'Wool hat and gloves',
                'Scarf',
                'Insulated boots'
            ])
        elif temperature < 10:
            outfit_recommendations['recommendations'].extend([
                'Medium-weight jacket',
                'Sweater or fleece',
                'Long pants',
                'Closed-toe shoes',
                'Light gloves'
            ])
        elif temperature < 20:
            outfit_recommendations['recommendations'].extend([
                'Light jacket or cardigan',
                'Long-sleeve shirt',
                'Jeans or long pants',
                'Comfortable shoes'
            ])
        else:
            outfit_recommendations['recommendations'].extend([
                'T-shirt or light blouse',
                'Shorts or light pants',
                'Sandals or breathable shoes',
                'Sunglasses'
            ])

        # Weather condition-based recommendations
        if 'rain' in weather_condition:
            outfit_recommendations['recommendations'].extend([
                'Waterproof jacket or umbrella',
                'Water-resistant shoes',
                'Quick-dry clothing'
            ])
        elif 'snow' in weather_condition:
            outfit_recommendations['recommendations'].extend([
                'Waterproof boots',
                'Snow pants',
                'Waterproof gloves'
            ])
        elif 'clear' in weather_condition and temperature > 20:
            outfit_recommendations['recommendations'].extend([
                'Sunscreen',
                'Hat for sun protection'
            ])

        # Wind-based recommendations
        if wind_speed > 10:
            outfit_recommendations['recommendations'].append('Windbreaker or wind-resistant outer layer')

        return outfit_recommendations

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Feedback route
@app.post("/submit-feedback")
async def submit_feedback(request: Request, comment: str = Form(...)):
    try:
        # Get current user from session
        current_username = get_current_user(request)

        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Get user's email
        cur.execute("SELECT email FROM users WHERE username = %s", (current_username,))
        result = cur.fetchone()
        
        if not result:
            raise HTTPException(status_code=400, detail="User not found")
        
        user_email = result[0]

        # Insert feedback into database
        cur.execute(
            "INSERT INTO feedback (username, email, comment) VALUES (%s, %s, %s)",
            (current_username, user_email, comment)
        )

        conn.commit()
        return {"message": "Feedback submitted successfully"}

    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

# Logout route
@app.post("/logout")
async def logout(request: Request):
    try:
        session_id = request.cookies.get("session_id")
        if session_id in active_sessions:
            del active_sessions[session_id]
        
        response = RedirectResponse(url="/login", status_code=303)
        response.delete_cookie("session_id")
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Create events table
@app.on_event("startup")
async def create_tables():
    try:
        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Create events table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                destination VARCHAR(255) NOT NULL,
                event_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error creating tables: {str(e)}")

# Add event route
@app.post("/add-event")
async def add_event(request: Request, title: str = Form(...), destination: str = Form(...), event_date: str = Form(...)):
    try:
        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Insert event into database
        cur.execute(
            "INSERT INTO events (title, destination, event_date) VALUES (%s, %s, %s)",
            (title, destination, event_date)
        )

        conn.commit()
        return {"message": "Event added successfully"}

    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

# Get events route
@app.get("/get-events")
async def get_events():
    try:
        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Get all events
        cur.execute("SELECT id, title, destination, event_date FROM events")
        events = cur.fetchall()

        # Format events for FullCalendar
        formatted_events = []
        for event in events:
            formatted_events.append({
                'id': event[0],
                'title': f"{event[1]} - {event[2]}",  # Combine title and destination
                'start': event[3].strftime('%Y-%m-%d')
            })

        return formatted_events

    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

# Delete event route
@app.delete("/delete-event/{event_id}")
async def delete_event(event_id: int):
    try:
        conn = psycopg2.connect(
            dbname='weather_app',
            user='weatherwise',
            password='ROOT',
            host='localhost',
            port='5432'
        )
        cur = conn.cursor()

        # Delete event from database
        cur.execute("DELETE FROM events WHERE id = %s", (event_id,))
        conn.commit()

        return {"message": "Event deleted successfully"}

    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

@app.get("/get-weather")
async def get_event_weather(destination: str):
    try:
        # Get weather data
        url = f"http://api.openweathermap.org/data/2.5/weather?q={destination}&appid={OPENWEATHER_API_KEY}&units=metric"
        response = requests.get(url)

        if response.status_code != 200:
            raise HTTPException(status_code=404, detail="Destination not found in OpenWeatherMap")

        data = response.json()
        
        return {
            "temp": round(data["main"]["temp"], 1),
            "description": data["weather"][0]["description"],
            "humidity": data["main"]["humidity"],
            "windSpeed": data["wind"]["speed"]
        }

    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=f"API error: {str(e)}")

# HERE Maps API route
@app.get("/get-route")
async def get_route(start_city: str, end_city: str):
    try:
        print(f"Calculating route from {start_city} to {end_city}")
        
        # First, geocode both cities
        geocoder_url = f"https://geocode.search.hereapi.com/v1/geocode?q={start_city}&apiKey={HERE_API_KEY}"
        print(f"Geocoding start city: {geocoder_url}")
        start_response = requests.get(geocoder_url)
        if start_response.status_code != 200:
            print(f"Error geocoding start city: {start_response.status_code}")
            print(f"Response content: {start_response.text}")
            raise HTTPException(status_code=404, detail=f"Could not find start city: {start_city}")
        
        start_data = start_response.json()
        if not start_data.get('items'):
            print("No results found for start city")
            print(f"Response content: {start_data}")
            raise HTTPException(status_code=404, detail=f"Could not find start city: {start_city}")
        
        start_position = start_data['items'][0]['position']
        print(f"Start city coordinates: {start_position}")
        
        # Geocode end city
        geocoder_url = f"https://geocode.search.hereapi.com/v1/geocode?q={end_city}&apiKey={HERE_API_KEY}"
        print(f"Geocoding end city: {geocoder_url}")
        end_response = requests.get(geocoder_url)
        if end_response.status_code != 200:
            print(f"Error geocoding end city: {end_response.status_code}")
            print(f"Response content: {end_response.text}")
            raise HTTPException(status_code=404, detail=f"Could not find end city: {end_city}")
        
        end_data = end_response.json()
        if not end_data.get('items'):
            print("No results found for end city")
            print(f"Response content: {end_data}")
            raise HTTPException(status_code=404, detail=f"Could not find end city: {end_city}")
        
        end_position = end_data['items'][0]['position']
        print(f"End city coordinates: {end_position}")
        
        # Calculate route
        routing_url = f"https://router.hereapi.com/v8/routes?transportMode=car&origin={start_position['lat']},{start_position['lng']}&destination={end_position['lat']},{end_position['lng']}&return=polyline&apiKey={HERE_API_KEY}"
        print(f"Calculating route: {routing_url}")
        route_response = requests.get(routing_url)
        
        if route_response.status_code != 200:
            print(f"Error calculating route: {route_response.status_code}")
            print(f"Response content: {route_response.text}")
            raise HTTPException(status_code=500, detail="Could not calculate route")
        
        route_data = route_response.json()
        print("Route data received")
        print(f"Route data: {route_data}")
        
        if not route_data.get('routes') or not route_data['routes'][0].get('sections'):
            print("No route found in response")
            print(f"Route data: {route_data}")
            raise HTTPException(status_code=500, detail="No route found between these cities")
        
        response_data = {
            "start": {
                "lat": start_position['lat'],
                "lng": start_position['lng'],
                "title": start_data['items'][0]['title']
            },
            "end": {
                "lat": end_position['lat'],
                "lng": end_position['lng'],
                "title": end_data['items'][0]['title']
            },
            "route": {
                "polyline": route_data['routes'][0]['sections'][0]['polyline']
            }
        }
        print("Sending response:", response_data)
        return response_data
        
    except Exception as e:
        print(f"Error in route calculation: {str(e)}")
        print(f"Error type: {type(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/get-route-weather")
async def get_route_weather(start_city: str, end_city: str, date: str):
    try:
        # First geocode both cities to get their coordinates
        start_geocode_url = f"https://geocode.search.hereapi.com/v1/geocode?q={start_city}&apiKey={HERE_API_KEY}"
        end_geocode_url = f"https://geocode.search.hereapi.com/v1/geocode?q={end_city}&apiKey={HERE_API_KEY}"
        
        start_response = requests.get(start_geocode_url)
        end_response = requests.get(end_geocode_url)
        
        if start_response.status_code != 200 or end_response.status_code != 200:
            raise HTTPException(status_code=404, detail="Could not find one or both cities")
        
        start_data = start_response.json()
        end_data = end_response.json()
        
        if not start_data.get('items') or not end_data.get('items'):
            raise HTTPException(status_code=404, detail="Could not find one or both cities")
        
        start_position = start_data['items'][0]['position']
        end_position = end_data['items'][0]['position']
        
        # Calculate route with coordinates
        route_url = f"https://router.hereapi.com/v8/routes?transportMode=car&origin={start_position['lat']},{start_position['lng']}&destination={end_position['lat']},{end_position['lng']}&return=summary,polyline&apiKey={HERE_API_KEY}"
        route_response = requests.get(route_url)
        
        if route_response.status_code != 200:
            raise HTTPException(status_code=404, detail="Could not calculate route between cities")
        
        route_data = route_response.json()
        
        # Get the route points
        route_points = []
        if 'routes' in route_data and len(route_data['routes']) > 0:
            route = route_data['routes'][0]
            if 'sections' in route and len(route['sections']) > 0:
                section = route['sections'][0]
                
                # Calculate total distance
                total_distance = section.get('summary', {}).get('length', 0) / 1000  # Convert to kilometers
                
                # Determine number of points based on distance
                # For every 100km, we'll add a point, with a minimum of 5 points
                num_points = max(5, int(total_distance / 100))
                
                # Generate points along the route
                for i in range(num_points + 1):  # +1 to include end point
                    ratio = i / num_points
                    point = {
                        "lat": start_position['lat'] + (end_position['lat'] - start_position['lat']) * ratio,
                        "lng": start_position['lng'] + (end_position['lng'] - start_position['lng']) * ratio
                    }
                    route_points.append(point)
        
        # Get weather for each point
        weather_points = []
        seen_cities = set()  # Keep track of cities we've already seen
        
        for point in route_points:
            try:
                # Get weather data for the point
                weather_url = f"http://api.openweathermap.org/data/2.5/weather?lat={point['lat']}&lon={point['lng']}&appid={OPENWEATHER_API_KEY}&units=metric"
                weather_response = requests.get(weather_url)
                
                if weather_response.status_code == 200:
                    weather_data = weather_response.json()
                    city_name = weather_data["name"]
                    
                    # Only add weather data if we haven't seen this city before
                    if city_name not in seen_cities:
                        seen_cities.add(city_name)
                        weather_points.append({
                            "location": city_name,
                            "temperature": round(weather_data["main"]["temp"], 1),
                            "conditions": weather_data["weather"][0]["description"],
                            "wind_speed": round(weather_data["wind"]["speed"] * 3.6, 1),  # Convert m/s to km/h
                            "precipitation": weather_data.get("rain", {}).get("1h", 0) * 100  # Convert to percentage
                        })
            except Exception as e:
                print(f"Error getting weather for point: {str(e)}")
                continue
        
        if not weather_points:
            raise HTTPException(status_code=500, detail="Could not fetch weather data for any points along the route")
        
        return {"weather_points": weather_points}
        
    except Exception as e:
        print(f"Error in get_route_weather: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
