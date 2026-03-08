"""
AgriGPT Weather API Module
Fetches live weather data from OpenWeatherMap API
"""

import os
import requests
import json
from datetime import datetime

# OpenWeatherMap API configuration
OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5"

def _get_api_key():
    """Get API key dynamically (env may be loaded after module import)."""
    return os.getenv('OPENWEATHER_API_KEY', '')

# Fallback to local data if API fails
LOCAL_WEATHER_FILE = os.path.join(os.path.dirname(__file__), '..', 'datasets', 'weather_data.json')

# Major agricultural cities in India
AGRICULTURAL_CITIES = {
    'hyderabad': {'lat': 17.385, 'lon': 78.4867, 'state': 'Telangana'},
    'bangalore': {'lat': 12.9716, 'lon': 77.5946, 'state': 'Karnataka'},
    'chennai': {'lat': 13.0827, 'lon': 80.2707, 'state': 'Tamil Nadu'},
    'mumbai': {'lat': 19.0760, 'lon': 72.8777, 'state': 'Maharashtra'},
    'delhi': {'lat': 28.6139, 'lon': 77.2090, 'state': 'Delhi'},
    'pune': {'lat': 18.5204, 'lon': 73.8567, 'state': 'Maharashtra'},
    'ahmedabad': {'lat': 23.0225, 'lon': 72.5714, 'state': 'Gujarat'},
    'kolkata': {'lat': 22.5726, 'lon': 88.3639, 'state': 'West Bengal'},
    'jaipur': {'lat': 26.9124, 'lon': 75.7873, 'state': 'Rajasthan'},
    'lucknow': {'lat': 26.8467, 'lon': 80.9462, 'state': 'Uttar Pradesh'},
    'bhopal': {'lat': 23.2599, 'lon': 77.4126, 'state': 'Madhya Pradesh'},
    'patna': {'lat': 25.5941, 'lon': 85.1376, 'state': 'Bihar'},
    'chandigarh': {'lat': 30.7333, 'lon': 76.7794, 'state': 'Punjab'},
    'bhubaneswar': {'lat': 20.2961, 'lon': 85.8245, 'state': 'Odisha'},
    'raipur': {'lat': 21.2514, 'lon': 81.6296, 'state': 'Chhattisgarh'},
}


def get_weather(city=None, state=None, lat=None, lon=None):
    """
    Fetch weather data from OpenWeatherMap API or fallback to local data.
    
    Args:
        city: City name
        state: State name
        lat: Latitude (optional)
        lon: Longitude (optional)
    
    Returns:
        dict: Weather information
    """
    # Try live API first if key is available
    api_key = _get_api_key()
    print(f"[WeatherAPI] API key check: {'Valid' if api_key and api_key != 'your_openweather_api_key_here' else 'Invalid/Not set'}")
    print(f"[WeatherAPI] Request: city={city}, lat={lat}, lon={lon}")
    
    if api_key and api_key != 'your_openweather_api_key_here':
        try:
            result = _fetch_from_api(city, lat, lon, api_key)
            print(f"[WeatherAPI] Live API success: {result.get('location', {}).get('city', 'Unknown')}")
            return result
        except Exception as e:
            print(f"[WeatherAPI] API fetch failed: {e}, using local data")
    else:
        print(f"[WeatherAPI] No valid API key, skipping live API")
    
    # Fallback to local data
    print(f"[WeatherAPI] Falling back to local data")
    return _fetch_from_local(city, state)


def _reverse_geocode(lat, lon, api_key):
    """Reverse geocode coordinates to get location name."""
    try:
        geo_url = f"http://api.openweathermap.org/geo/1.0/reverse"
        params = {
            "lat": lat,
            "lon": lon,
            "limit": 1,
            "appid": api_key
        }
        response = requests.get(geo_url, params=params, timeout=10)
        data = response.json()
        if data:
            location = data[0]
            # Build location name: city, district, or locality
            name = location.get('name', '')
            state = location.get('state', '')
            if state:
                return f"{name}, {state}"
            return name
    except Exception as e:
        print(f"[WeatherAPI] Reverse geocoding failed: {e}")
    return None


def _fetch_from_api(city, lat, lon, api_key):
    """Fetch data from OpenWeatherMap API."""
    # Get coordinates
    if lat and lon:
        coords = {'lat': lat, 'lon': lon}
        # Try to get better location name via reverse geocoding
        location_name = _reverse_geocode(lat, lon, api_key)
    elif city and city.lower() in AGRICULTURAL_CITIES:
        coords = {
            'lat': AGRICULTURAL_CITIES[city.lower()]['lat'],
            'lon': AGRICULTURAL_CITIES[city.lower()]['lon']
        }
        location_name = city.title()
    else:
        # Use geocoding API to get coordinates
        geo_url = "http://api.openweathermap.org/geo/1.0/direct"
        geo_params = {
            "q": f"{city},IN",
            "limit": 1,
            "appid": api_key
        }
        geo_response = requests.get(geo_url, params=geo_params, timeout=10)
        geo_data = geo_response.json()
        if not geo_data:
            raise ValueError(f"City not found: {city}")
        coords = {'lat': geo_data[0]['lat'], 'lon': geo_data[0]['lon']}
        location_name = city.title()
    
    # Get current weather
    weather_url = f"{OPENWEATHER_BASE_URL}/weather"
    weather_params = {
        "lat": coords['lat'],
        "lon": coords['lon'],
        "appid": api_key,
        "units": "metric"
    }
    
    response = requests.get(weather_url, params=weather_params, timeout=10)
    response.raise_for_status()
    data = response.json()
    
    # Get forecast
    forecast_url = f"{OPENWEATHER_BASE_URL}/forecast"
    forecast_response = requests.get(forecast_url, params=weather_params, timeout=10)
    forecast_data = forecast_response.json()
    
    # Transform to our format
    current = data.get('main', {})
    weather = data.get('weather', [{}])[0]
    wind = data.get('wind', {})
    
    # Extract forecast for next 5 days
    forecast_list = []
    if forecast_data.get('list'):
        for item in forecast_data['list'][:5]:  # Next 5 time periods
            forecast_list.append({
                "datetime": item.get('dt_txt', ''),
                "temperature": item.get('main', {}).get('temp', 0),
                "description": item.get('weather', [{}])[0].get('description', ''),
                "humidity": item.get('main', {}).get('humidity', 0),
                "rain_chance": item.get('pop', 0) * 100  # Probability of precipitation
            })
    
    # Use reverse geocoded name if available, otherwise fall back to API name or provided city
    display_city = location_name or data.get('name', 'Unknown')
    
    return {
        "location": {
            "city": display_city,
            "country": data.get('sys', {}).get('country', 'IN'),
            "lat": coords['lat'],
            "lon": coords['lon']
        },
        "current": {
            "temperature": current.get('temp', 0),
            "feels_like": current.get('feels_like', 0),
            "humidity": current.get('humidity', 0),
            "pressure": current.get('pressure', 0),
            "description": weather.get('description', ''),
            "main": weather.get('main', ''),
            "wind_speed": wind.get('speed', 0),
            "wind_direction": wind.get('deg', 0),
            "visibility": data.get('visibility', 0) / 1000,  # Convert to km
            "cloudiness": data.get('clouds', {}).get('all', 0),
            "rain_1h": data.get('rain', {}).get('1h', 0),
            "timestamp": datetime.fromtimestamp(data.get('dt', 0)).strftime('%Y-%m-%d %H:%M:%S')
        },
        "forecast": forecast_list,
        "source": "OpenWeatherMap Live API"
    }


def _fetch_from_local(city, state):
    """Fetch data from local JSON file."""
    try:
        with open(LOCAL_WEATHER_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[WeatherAPI] Local data load failed: {e}")
        return {"error": "Weather data unavailable"}
    
    regions = data.get('regions', [])
    
    # Try to find matching region
    for region in regions:
        city_match = city and city.lower() in region.get('district', '').lower()
        state_match = state and state.lower() in region.get('state', '').lower()
        
        if city_match or state_match:
            return {
                "location": {
                    "city": region.get('district', 'Unknown'),
                    "state": region.get('state', 'Unknown')
                },
                "current": region.get('current', {}),
                "forecast": region.get('forecast', []),
                "agriculture_advisory": region.get('agriculture_advisory', {}),
                "source": "Local Database"
            }
    
    # Return first region as default
    if regions:
        region = regions[0]
        return {
            "location": {
                "city": region.get('district', 'Unknown'),
                "state": region.get('state', 'Unknown')
            },
            "current": region.get('current', {}),
            "forecast": region.get('forecast', []),
            "agriculture_advisory": region.get('agriculture_advisory', {}),
            "source": "Local Database (Default)"
        }
    
    return {"error": "No weather data available"}


def get_agriculture_weather_advisory(crop, weather_data):
    """
    Generate agriculture-specific weather advisory based on crop and weather.
    
    Args:
        crop: Crop name
        weather_data: Weather data dict
    
    Returns:
        dict: Advisory recommendations
    """
    current = weather_data.get('current', {})
    temp = current.get('temperature', 25)
    humidity = current.get('humidity', 60)
    rain_chance = current.get('rain_chance', 0)
    
    advisory = {
        "irrigation": "",
        "pest_risk": "",
        "field_operations": "",
        "harvesting": ""
    }
    
    # Temperature-based advice
    if temp > 35:
        advisory["irrigation"] = "High temperature alert: Increase irrigation frequency"
    elif temp < 15:
        advisory["irrigation"] = "Low temperature: Reduce irrigation"
    else:
        advisory["irrigation"] = "Temperature optimal for irrigation"
    
    # Humidity-based pest risk
    if humidity > 80:
        advisory["pest_risk"] = "High humidity: Monitor for fungal diseases and pests"
    elif humidity < 40:
        advisory["pest_risk"] = "Low humidity: Check for mite infestations"
    else:
        advisory["pest_risk"] = "Humidity levels normal"
    
    # Rain forecast
    if rain_chance > 70:
        advisory["field_operations"] = "Rain expected: Avoid field operations"
        advisory["harvesting"] = "Postpone harvesting due to rain forecast"
    elif rain_chance > 40:
        advisory["field_operations"] = "Possible rain: Plan field work accordingly"
        advisory["harvesting"] = "Monitor weather for harvesting window"
    else:
        advisory["field_operations"] = "Good conditions for field operations"
        advisory["harvesting"] = "Favorable conditions for harvesting"
    
    return advisory
