"""
AgriGPT - AI Assistant for Indian Agriculture
Main HTTP Server with routing for pages and API endpoints.
Uses Python http.server (no Flask/Django).
"""

import http.server
import json
import os
import sys
import urllib.parse

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from chatbot.intent_classifier import IntentClassifier
from chatbot.entity_extractor import EntityExtractor
from chatbot.response_generator import ResponseGenerator
from utils.translator import Translator

# Import API modules for dynamic data fetching
from apis.market_api import get_market_prices, get_price_trends
from apis.weather_api import get_weather, get_agriculture_weather_advisory
from apis.schemes_api import get_all_schemes, get_scheme_by_name, get_related_schemes, get_scheme_summary

# Load .env file
def load_env():
    env_path = os.path.join(PROJECT_ROOT, '.env')
    config = {}
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    config[key.strip()] = value.strip()
                    os.environ[key.strip()] = value.strip()
    return config

CONFIG = load_env()

# Initialize AI components
classifier = IntentClassifier()
extractor = EntityExtractor()
generator = ResponseGenerator()
translator = Translator()

# AI Provider integration (OpenAI or Groq)
ai_client = None
AI_MODE = CONFIG.get('AI_MODE', 'local')
AI_PROVIDER = CONFIG.get('AI_PROVIDER', 'local')

if AI_PROVIDER == 'groq':
    try:
        from groq import Groq
        api_key = CONFIG.get('GROQ_API_KEY', '')
        if api_key and api_key != 'your_groq_api_key_here':
            ai_client = Groq(api_key=api_key)
            print(f"[AgriGPT] Groq integration enabled (FREE AI)")
        else:
            print("[AgriGPT] Groq API key not configured. Using local NLP only.")
            AI_PROVIDER = 'local'
    except ImportError:
        print("[AgriGPT] groq package not installed. Using local NLP only.")
        AI_PROVIDER = 'local'
elif AI_MODE in ('openai', 'hybrid'):
    try:
        import openai
        api_key = CONFIG.get('OPENAI_API_KEY', '')
        if api_key and api_key != 'your_openai_api_key_here':
            ai_client = openai.OpenAI(api_key=api_key)
            print(f"[AgriGPT] OpenAI integration enabled (mode: {AI_MODE})")
        else:
            print("[AgriGPT] OpenAI API key not configured. Using local NLP only.")
            AI_MODE = 'local'
    except ImportError:
        print("[AgriGPT] openai package not installed. Using local NLP only.")
        AI_MODE = 'local'

def translate_text(text, lang):
    """Translate text to the specified language."""
    if lang == "en":
        return text
    # For demo purposes, add language prefix
    # In production, this would use a proper translation service
    lang_prefix = {"hi": "[हिंदी] ", "te": "[తెలుగు] "}
    return lang_prefix.get(lang, f"[{lang.upper()}] ") + text

def fetch_dynamic_data(intent, entities, lat=None, lon=None):
    """
    Fetch dynamic data from APIs based on intent and entities.
    This is the RAG (Retrieval Augmented Generation) data fetcher.
    
    Args:
        intent: Classified intent
        entities: Extracted entities
        lat: GPS latitude (optional)
        lon: GPS longitude (optional)
    """
    data = {}
    
    try:
        # Market prices intent
        if intent == "market_price":
            crop = entities.get("crop", "")
            location = entities.get("location", "")
            market_data = get_market_prices(crop=crop, state=location, limit=5)
            if market_data.get("prices"):
                data["market_prices"] = market_data
        
        # Weather intent - use GPS if available, otherwise use location from query
        elif intent == "weather":
            crop = entities.get("crop", "")
            
            # Priority: GPS coordinates > location from query > location from entities > default
            if lat and lon:
                # Use GPS coordinates for precise location
                print(f"[AgriGPT] Using GPS coordinates: lat={lat}, lon={lon}")
                weather_data = get_weather(lat=lat, lon=lon)
            elif entities.get("location"):
                # Use location from entity extraction
                location = entities.get("location", "")
                print(f"[AgriGPT] Using location from entities: {location}")
                weather_data = get_weather(city=location)
            else:
                # Fallback to default (will show error asking for location)
                print("[AgriGPT] No location provided, using default")
                weather_data = get_weather()
            
            if "error" not in weather_data:
                data["weather"] = weather_data
                if crop:
                    data["advisory"] = get_agriculture_weather_advisory(crop, weather_data)
        
        # Scheme intent
        elif intent == "scheme_info":
            scheme = entities.get("scheme", "")
            if scheme:
                scheme_data = get_scheme_by_name(scheme)
                if scheme_data:
                    data["scheme"] = scheme_data
            # Also get related schemes
            crop = entities.get("crop", "")
            if crop:
                related = get_related_schemes(crop=crop)
                if related:
                    data["related_schemes"] = related[:3]
    
    except Exception as e:
        print(f"[AgriGPT] Dynamic data fetch error: {e}")
    
    return data


def get_ai_response(query, local_response, lang="en", dynamic_data=None):
    """Get enhanced response from AI (Groq or OpenAI) with RAG context."""
    if not ai_client:
        return None
    
    # Build system prompt
    system_prompt = """You are AgriGPT, an expert AI assistant for Indian agriculture.
You help farmers, students, and agriculture professionals with reliable information about:
- Crop best practices, fertilizers, irrigation
- Market prices (Agmarknet data)
- Weather and rainfall insights
- Soil health management
- Government schemes (PM Kisan, PMFBY, etc.)
- Pest and disease control
- Crop insurance

Always provide specific, actionable advice. Reference ICAR guidelines when relevant.
Use emojis for better readability. Format responses with markdown.
If you have context data provided, incorporate it in your answer.

You have access to real-time data through RAG (Retrieval Augmented Generation):
- Live mandi prices from Agmarknet
- Current weather data
- Government scheme details
- Crop advisory information"""

    # Add language instruction - CRITICAL: Must respond in user's selected language
    lang_names = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil"}
    target_lang = lang_names.get(lang, 'English')
    system_prompt += f"""

CRITICAL INSTRUCTION: You MUST respond entirely in {target_lang} language.
- The user interface is currently set to {target_lang}
- Even if the user's question is in English, you MUST answer in {target_lang}
- Translate all your knowledge and responses to {target_lang}
- Use {target_lang} script and vocabulary throughout your response
- Do not mix English words unless they are technical terms without {target_lang} equivalents"""

    # Build context from local response and dynamic data
    context_parts = []
    
    if local_response and local_response.get("data"):
        context_parts.append(f"Local database context: {json.dumps(local_response['data'], default=str)[:1500]}")
    
    if dynamic_data:
        if "market_prices" in dynamic_data:
            prices = dynamic_data["market_prices"]
            context_parts.append(f"Live market prices: {json.dumps(prices, default=str)[:800]}")
                
        if "weather" in dynamic_data:
            weather = dynamic_data["weather"]
            context_parts.append(f"Current weather: {json.dumps(weather, default=str)[:800]}")
        
        if "scheme" in dynamic_data:
            scheme = dynamic_data["scheme"]
            context_parts.append(f"Scheme details: {json.dumps(scheme, default=str)[:800]}")
        
        if "advisory" in dynamic_data:
            advisory = dynamic_data["advisory"]
            context_parts.append(f"Agriculture advisory: {json.dumps(advisory, default=str)[:500]}")
    
    context = "\n\n".join(context_parts)
    
    user_content = query
    if context:
        user_content += f"\n\n[CONTEXT DATA]\n{context}\n\nUse the above context data to provide an accurate, specific response."

    try:
        if AI_PROVIDER == 'groq':
            # Use Groq API
            model = "llama-3.3-70b-versatile"  # Best quality model
            response = ai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            return response.choices[0].message.content
        else:
            # Use OpenAI API
            response = ai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            return response.choices[0].message.content
    except Exception as e:
        print(f"[AgriGPT] AI error ({AI_PROVIDER}): {e}")
        return None


# MIME types for static files
MIME_TYPES = {
    '.html': 'text/html',
    '.css': 'text/css',
    '.js': 'application/javascript',
    '.json': 'application/json',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon',
    '.woff': 'font/woff',
    '.woff2': 'font/woff2',
    '.ttf': 'font/ttf',
    '.webp': 'image/webp',
}

# Page routes
PAGE_ROUTES = {
    '/': 'index.html',
    '/chat': 'chat.html',
    '/market': 'market.html',
    '/weather': 'weather.html',
    '/crop-advisory': 'crop_advisory.html',
    '/schemes': 'schemes.html',
    '/soil': 'soil.html',
    '/about': 'about.html',
    '/contact': 'contact.html',
}


class AgriGPTHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler for AgriGPT."""

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query_string = urllib.parse.parse_qs(parsed.query)

        # API endpoints
        if path.startswith('/api/'):
            self._handle_api(path, query_string)
        # Page routes
        elif path in PAGE_ROUTES:
            self._serve_template(PAGE_ROUTES[path])
        # Static files
        elif path.startswith('/static/'):
            self._serve_static(path)
        else:
            self._send_error(404, "Page not found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else '{}'

        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = {}

        if path == '/api/chat':
            self._handle_chat_post(data)
        elif path == '/api/contact':
            self._handle_contact(data)
        elif path == '/weather':
            self._handle_weather_endpoint({}, data)
        else:
            self._send_error(404, "Endpoint not found")

    def _handle_api(self, path, params):
        """Route API requests."""
        if path == '/api/chat':
            query = params.get('query', [''])[0]
            lang = params.get('lang', ['en'])[0]
            self._process_chat(query, lang)
        elif path == '/api/market-prices':
            self._handle_market_api(params)
        elif path == '/api/weather':
            self._handle_weather_api(params)
        elif path == '/weather':
            # Dedicated weather endpoint with GPS support
            self._handle_weather_endpoint(params, data if method == 'POST' else None)
        elif path == '/api/schemes':
            self._handle_schemes_api(params)
        elif path == '/api/crops':
            self._handle_crops_api(params)
        elif path == '/api/soil':
            self._handle_soil_api(params)
        elif path == '/api/pests':
            self._handle_pests_api(params)
        elif path == '/api/translations':
            lang = params.get('lang', ['en'])[0]
            strings = translator.get_strings(lang)
            self._send_json(strings)
        elif path == '/api/languages':
            self._send_json({"languages": translator.get_supported_languages()})
        else:
            self._send_error(404, "API endpoint not found")

    def _process_chat(self, query, lang="en", lat=None, lon=None, explicit_location=None):
        """
        Process a chat query through the RAG (Retrieval Augmented Generation) pipeline.
        
        Args:
            query: User's question
            lang: Language code (en, hi, te)
            lat: GPS latitude (optional, for weather queries)
            lon: GPS longitude (optional, for weather queries)
            explicit_location: Explicit location from user (optional, for weather queries)
        """
        if not query:
            self._send_json({
                "answer": "Please ask a question about agriculture!",
                "intent": "none",
                "entities": {},
                "sources": []
            })
            return

        # Step 1: Detect language
        detected_lang = translator.detect_language(query)

        # Step 2: Classify intent
        intent_result = classifier.classify(query)
        intent = intent_result["intent"]

        # Step 3: Extract entities
        entities = extractor.extract(query)
        
        # Add explicit location to entities if provided (from frontend)
        if explicit_location:
            entities['location'] = explicit_location
            print(f"[AgriGPT] Explicit location provided: {explicit_location}")

        # Step 4: RAG - Fetch dynamic data from APIs
        # Pass GPS coordinates if this is a weather query
        print(f"[AgriGPT] Fetching dynamic data with lat={lat}, lon={lon}")
        dynamic_data = fetch_dynamic_data(intent, entities, lat, lon)
        print(f"[AgriGPT] Dynamic data fetched: {list(dynamic_data.keys())}")
        if 'weather' in dynamic_data:
            print(f"[AgriGPT] Weather location: {dynamic_data['weather'].get('location', {})}")

        # Step 5: Generate local response
        local_response = generator.generate(intent, entities, query, dynamic_data)

        # Step 6: Enhance with AI (Groq or OpenAI) using RAG context
        if ai_client and AI_PROVIDER != 'local':
            ai_response = get_ai_response(query, local_response, lang, dynamic_data)
            if ai_response:
                if AI_PROVIDER == 'groq':
                    local_response["answer"] = ai_response
                    local_response["sources"].append("Groq Llama3 + RAG")
                elif AI_MODE == 'openai':
                    local_response["answer"] = ai_response
                    local_response["sources"].append("OpenAI GPT + RAG")
                else:
                    local_response["ai_enhanced"] = ai_response
                    local_response["sources"].append(f"{AI_PROVIDER.upper()} + RAG (Enhanced)")

        # Step 7: Translate local response if needed
        if lang != "en" and AI_MODE == 'local':
            local_response["answer"] = translate_text(local_response["answer"], lang)

        # Step 8: Add explainability with RAG info
        local_response["explainability"] = {
            "intent_detected": intent,
            "confidence": intent_result["confidence"],
            "matched_keywords": intent_result["matched_keywords"],
            "entities_found": {k: v for k, v in entities.items() if v},
            "data_source": local_response.get("type", "knowledge_base"),
            "language_detected": detected_lang,
            "ai_provider": AI_PROVIDER,
            "ai_mode": AI_MODE,
            "rag_data_fetched": bool(dynamic_data),
            "rag_sources": list(dynamic_data.keys()) if dynamic_data else [],
            "gps_location": {"lat": lat, "lon": lon} if lat and lon else None
        }

        self._send_json(local_response)

    def _handle_chat_post(self, data):
        """Handle POST /api/chat."""
        query = data.get('query', '')
        lang = data.get('lang', 'en')
        # Get GPS coordinates if provided (for weather queries)
        lat = data.get('lat')
        lon = data.get('lon')
        # Get explicit location if provided (fallback for weather)
        explicit_location = data.get('location')
        self._process_chat(query, lang, lat, lon, explicit_location)

    def _handle_market_api(self, params):
        """Handle GET /api/market-prices using RAG pipeline."""
        crop = params.get('crop', [''])[0]
        state = params.get('state', [''])[0]
        district = params.get('district', [''])[0]
        city = params.get('city', [''])[0]
        
        # If city provided, try to find matching markets
        if city:
            print(f"[MarketAPI] Searching for city: {city}")
            # Try to find markets in this city/district
            result = get_market_prices(crop=crop, state=state, district=city, limit=50)
            # If no results, try state-level search
            if result.get('count', 0) == 0:
                # Map city to state for broader search
                city_to_state = {
                    'vellore': 'Tamil Nadu', 'katpadi': 'Tamil Nadu', 'chennai': 'Tamil Nadu',
                    'coimbatore': 'Tamil Nadu', 'madurai': 'Tamil Nadu',
                    'hyderabad': 'Telangana', 'warangal': 'Telangana',
                    'bangalore': 'Karnataka', 'mumbai': 'Maharashtra', 'delhi': 'Delhi',
                    'pune': 'Maharashtra', 'ahmedabad': 'Gujarat', 'kolkata': 'West Bengal',
                    'jaipur': 'Rajasthan', 'lucknow': 'Uttar Pradesh', 'bhopal': 'Madhya Pradesh',
                    'patna': 'Bihar', 'chandigarh': 'Punjab', 'bhubaneswar': 'Odisha', 'raipur': 'Chhattisgarh'
                }
                state = city_to_state.get(city.lower(), '')
                if state:
                    print(f"[MarketAPI] Trying state-level search: {state}")
                    result = get_market_prices(crop=crop, state=state, limit=50)
        else:
            # No city specified - return all India markets
            print("[MarketAPI] Returning all India markets")
            result = get_market_prices(crop=crop, limit=100)
        
        self._send_json(result)

    def _handle_weather_api(self, params):
        """Handle GET /api/weather using RAG pipeline."""
        city = params.get('city', [''])[0]
        state = params.get('state', [''])[0]

        # Use the new weather API with live data fetching
        result = get_weather(city=city, state=state)
        if "error" not in result:
            self._send_json(result)
        else:
            # Fallback to local data
            data = generator._load_json('weather_data.json')
            regions = data.get('regions', [])
            results = []
            for region in regions:
                state_match = not state or state.lower() in region.get('state', '').lower()
                if state_match:
                    results.append(region)
            self._send_json({"weather": results, "count": len(results), "source": "Local Database"})

    def _handle_weather_endpoint(self, params, data):
        """
        Handle /weather endpoint with GPS support.
        Accepts lat/lon from POST body or query params.
        """
        # Get coordinates from POST body or GET params
        if data:
            lat = data.get('lat')
            lon = data.get('lon')
            city = data.get('city', '')
        else:
            lat = params.get('lat', [''])[0]
            lon = params.get('lon', [''])[0]
            city = params.get('city', [''])[0]
            # Convert string to float if provided
            if lat:
                try:
                    lat = float(lat)
                except:
                    lat = None
            if lon:
                try:
                    lon = float(lon)
                except:
                    lon = None
        
        # Log received coordinates for debugging
        print(f"[AgriGPT] /weather endpoint - lat={lat}, lon={lon}, city={city}")
        
        # Fetch weather using GPS coordinates if available
        if lat and lon:
            result = get_weather(lat=lat, lon=lon)
        elif city:
            result = get_weather(city=city)
        else:
            self._send_json({
                "error": "Please provide either GPS coordinates (lat, lon) or a city name",
                "example": {"lat": 12.9716, "lon": 77.5946, "city": "Bangalore"}
            })
            return
        
        if "error" not in result:
            self._send_json(result)
        else:
            self._send_json({"error": result.get("error", "Failed to fetch weather data")})

    def _handle_schemes_api(self, params):
        """Handle GET /api/schemes using RAG pipeline."""
        category = params.get('category', [''])[0]
        search = params.get('search', [''])[0]

        # Use the new schemes API
        result = get_all_schemes(category=category, search=search)
        self._send_json(result)

    def _handle_crops_api(self, params):
        """Handle GET /api/crops."""
        name = params.get('name', [''])[0]
        category = params.get('category', [''])[0]

        data = generator._load_json('crops.json')
        crops = data.get('crops', [])

        if name:
            crops = [c for c in crops if name.lower() in c['name'].lower()]
        if category:
            crops = [c for c in crops if category.lower() in c.get('category', '').lower()]

        self._send_json({"crops": crops, "count": len(crops)})

    def _handle_soil_api(self, params):
        """Handle GET /api/soil."""
        soil_type = params.get('type', [''])[0]
        data = generator._load_json('soil.json')
        soils = data.get('soil_types', [])

        if soil_type:
            soils = [s for s in soils if soil_type.lower() in s['name'].lower()]

        self._send_json({"soil_types": soils, "count": len(soils)})

    def _handle_pests_api(self, params):
        """Handle GET /api/pests."""
        crop = params.get('crop', [''])[0]
        name = params.get('name', [''])[0]

        data = generator._load_json('pests.json')
        pests = data.get('pests', [])

        if crop:
            pests = [p for p in pests if any(crop.lower() in c.lower() for c in p.get('crops', []))]
        if name:
            pests = [p for p in pests if name.lower() in p['name'].lower()]

        self._send_json({"pests": pests, "count": len(pests)})

    def _handle_contact(self, data):
        """Handle contact form submission."""
        name = data.get('name', '')
        email = data.get('email', '')
        subject = data.get('subject', '')
        message = data.get('message', '')

        if not all([name, email, message]):
            self._send_json({"success": False, "error": "All fields are required"}, 400)
            return

        print(f"[Contact] From: {name} ({email}) - {subject}: {message[:100]}")
        self._send_json({"success": True, "message": "Thank you! We'll respond soon."})

    def _serve_template(self, template_name):
        """Serve an HTML template."""
        template_path = os.path.join(PROJECT_ROOT, 'templates', template_name)
        if os.path.exists(template_path):
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        else:
            self._send_error(404, f"Template {template_name} not found")

    def _serve_static(self, path):
        """Serve a static file."""
        file_path = os.path.join(PROJECT_ROOT, path.lstrip('/'))
        if os.path.exists(file_path) and os.path.isfile(file_path):
            ext = os.path.splitext(file_path)[1].lower()
            mime = MIME_TYPES.get(ext, 'application/octet-stream')
            with open(file_path, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-type', mime)
            self.send_header('Cache-Control', 'public, max-age=3600')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(content)
        else:
            self._send_error(404, f"Static file not found: {path}")

    def _send_json(self, data, status=200):
        """Send a JSON response."""
        self.send_response(status)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False, default=str).encode('utf-8'))

    def _send_error(self, code, message):
        """Send an error response."""
        self.send_response(code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"error": message}).encode('utf-8'))

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        """Custom log format."""
        print(f"[AgriGPT] {self.client_address[0]} - {format % args}")


def main():
    host = CONFIG.get('SERVER_HOST', 'localhost')
    port = int(CONFIG.get('SERVER_PORT', '8000'))

    server = http.server.HTTPServer((host, port), AgriGPTHandler)
    ai_status = f"{AI_PROVIDER.upper()}"
    if AI_PROVIDER == 'groq':
        ai_status += " (FREE)"
    elif AI_PROVIDER == 'openai':
        ai_status += " (PAID)"
    else:
        ai_status = "LOCAL ONLY"
    
    print(f"""
╔══════════════════════════════════════════════╗
║       🌾 AgriGPT - Agriculture AI Assistant  ║
║══════════════════════════════════════════════║
║  Server: http://{host}:{port}              ║
║  AI Provider: {ai_status:<30s}║
║  Status: Running ✅                          ║
╚══════════════════════════════════════════════╝
    """)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[AgriGPT] Server stopped.")
        server.server_close()


if __name__ == '__main__':
    main()
