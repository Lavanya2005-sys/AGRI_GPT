"""
Response Generator for AgriGPT AI Assistant
Generates structured responses based on intent + entities by querying local datasets.
Also supports OpenAI API integration for hybrid mode.
"""

import json
import os

class ResponseGenerator:
    """Generates agriculture responses from local data and optionally OpenAI."""

    def __init__(self, data_dir=None):
        if data_dir is None:
            data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'datasets')
        self.data_dir = data_dir
        self._load_data()

    def _load_data(self):
        """Load all datasets into memory."""
        self.crops = self._load_json('crops.json').get('crops', [])
        self.schemes = self._load_json('schemes.json').get('schemes', [])
        self.soil_types = self._load_json('soil.json').get('soil_types', [])
        self.pests = self._load_json('pests.json').get('pests', [])
        self.markets = self._load_json('market_prices.json').get('markets', [])
        self.weather = self._load_json('weather_data.json').get('regions', [])
        self.knowledge = self._load_json('knowledge_base.json').get('qa_pairs', [])

    def _load_json(self, filename):
        try:
            filepath = os.path.join(self.data_dir, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}

    def generate(self, intent, entities, query="", dynamic_data=None):
        """
        Generate a response based on classified intent and extracted entities.
        
        Args:
            intent: Classified intent
            entities: Extracted entities
            query: Original user query
            dynamic_data: RAG-fetched dynamic data from APIs (optional)
        
        Returns:
            dict: Response with answer, data, and sources
        """
        handlers = {
            "market_price": self._handle_market_price,
            "weather": self._handle_weather,
            "crop_advice": self._handle_crop_advice,
            "fertilizer": self._handle_fertilizer,
            "pest_control": self._handle_pest_control,
            "soil": self._handle_soil,
            "scheme": self._handle_scheme,
            "insurance": self._handle_insurance,
            "irrigation": self._handle_irrigation,
            "general": self._handle_general
        }
        handler = handlers.get(intent, self._handle_general)
        response = handler(entities, query, dynamic_data)
        response["intent"] = intent
        response["entities"] = entities
        return response

    def _handle_market_price(self, entities, query, dynamic_data=None):
        crop = entities.get("crop")
        location = entities.get("location")
        
        # Use RAG data if available
        if dynamic_data and "market_prices" in dynamic_data:
            prices = dynamic_data["market_prices"].get("prices", [])
            if prices:
                answer = f"📊 **Live Market Prices**\n\n"
                for p in prices[:5]:
                    answer += f"🌾 **{p.get('crop', 'Unknown')}** at {p.get('market', 'Unknown')}\n"
                    answer += f"   Min: ₹{p.get('min_price', 0)}, Max: ₹{p.get('max_price', 0)}, Modal: ₹{p.get('modal_price', 0)}\n"
                    answer += f"   📍 {p.get('district', '')}, {p.get('state', '')}\n\n"
                return {
                    "answer": answer,
                    "type": "market_price",
                    "data": {"prices": prices},
                    "sources": [dynamic_data["market_prices"].get("source", "Agmarknet")]
                }
        
        # Fallback to local data
        results = []

        for market in self.markets:
            loc_match = not location or location.lower() in market["market"].lower() or location.lower() in market["district"].lower() or location.lower() in market["state"].lower()
            if loc_match:
                for crop_name, prices in market["crops"].items():
                    crop_match = not crop or crop.lower() in crop_name.lower()
                    if crop_match:
                        results.append({
                            "crop": crop_name,
                            "market": market["market"],
                            "state": market["state"],
                            "district": market["district"],
                            "min_price": prices["min"],
                            "max_price": prices["max"],
                            "modal_price": prices["modal"]
                        })

        if results:
            primary = results[0]
            answer = f"📊 **Market Price for {primary['crop']}**\n\n"
            answer += f"📍 Market: {primary['market']}, {primary['state']}\n"
            answer += f"💰 Modal Price: ₹{primary['modal_price']}/quintal\n"
            answer += f"📉 Min Price: ₹{primary['min_price']}/quintal\n"
            answer += f"📈 Max Price: ₹{primary['max_price']}/quintal\n"
            if len(results) > 1:
                answer += f"\n📋 Found prices in {len(results)} markets."
            return {"answer": answer, "data": results, "sources": ["Agmarknet Market Data"], "type": "market_price"}
        else:
            crop_text = crop if crop else "the requested crop"
            loc_text = f" in {location}" if location else ""
            return {
                "answer": f"Sorry, I couldn't find current price data for {crop_text}{loc_text}. Please try searching for a major crop (Rice, Wheat, Tomato, Onion, etc.) in a major market.",
                "data": [],
                "sources": ["Agmarknet Market Data"],
                "type": "market_price"
            }

    def _handle_weather(self, entities, query, dynamic_data=None):
        location = entities.get("location")
        state = entities.get("state")
        crop = entities.get("crop")
        
        # Use RAG data if available
        if dynamic_data and "weather" in dynamic_data:
            weather = dynamic_data["weather"]
            current = weather.get("current", {})
            location_info = weather.get("location", {})
            
            # Use the location from query if provided, otherwise from API response
            display_location = location or location_info.get('city', 'Unknown')
            
            answer = f"🌤️ **Weather for {display_location}**\n\n"
            answer += f"🌡️ Temperature: {current.get('temperature', 'N/A')}°C (feels like {current.get('feels_like', 'N/A')}°C)\n"
            answer += f"💧 Humidity: {current.get('humidity', 'N/A')}%\n"
            answer += f"☁️ Conditions: {current.get('description', 'N/A')}\n"
            answer += f"💨 Wind: {current.get('wind_speed', 'N/A')} m/s\n\n"
            
            if "advisory" in dynamic_data:
                adv = dynamic_data["advisory"]
                answer += f"🌾 **Agriculture Advisory**\n"
                answer += f"💧 {adv.get('irrigation', '')}\n"
                answer += f"🐛 {adv.get('pest_risk', '')}\n"
                answer += f"🚜 {adv.get('field_operations', '')}\n"
            
            return {
                "answer": answer,
                "type": "weather",
                "data": weather,
                "sources": [weather.get("source", "OpenWeatherMap")]
            }
        
        # Fallback to local data
        results = []

        for region in self.weather:
            if location and (location.lower() in region["district"].lower() or location.lower() in region["state"].lower()):
                results.append(region)
            elif state and state.lower() in region["state"].lower():
                results.append(region)

        if not results and self.weather:
            results = [self.weather[0]]

        if results:
            r = results[0]
            answer = f"🌤️ **Weather Report for {r['district']}, {r['state']}**\n\n"
            answer += f"🌡️ Temperature: {r['temp_min']}°C - {r['temp_max']}°C\n"
            answer += f"💧 Humidity: {r['humidity']}%\n"
            answer += f"🌧️ Rainfall Today: {r['rainfall_today']} mm\n"
            answer += f"📅 Weekly Rainfall: {r['rainfall_weekly']} mm\n"
            answer += f"📆 Monthly Rainfall: {r['rainfall_monthly']} mm\n"
            answer += f"🌾 Season: {r['season']}\n\n"
            answer += f"**7-Day Forecast:**\n"
            for i, day in enumerate(r['forecast'][:7]):
                answer += f"  Day {i+1}: {day}\n"
            answer += f"\n🌾 **Agricultural Advisory:** {r['advisory']}"
            return {"answer": answer, "data": results, "sources": ["Weather Data Service"], "type": "weather"}

        return {"answer": "Weather data not available for this location. Try major cities like Hyderabad, Bangalore, Pune, Delhi, etc.", "data": [], "sources": ["Weather Data Service"], "type": "weather"}

    def _handle_crop_advice(self, entities, query, dynamic_data=None):
        crop_name = entities.get("crop")
        if crop_name:
            for crop in self.crops:
                if crop_name.lower() == crop["name"].lower():
                    answer = f"🌾 **{crop['name']} - Crop Advisory**\n\n"
                    answer += f"📅 Season: {crop['season']}\n"
                    answer += f"⏱️ Duration: {crop['growing_period']}\n"
                    answer += f"🌡️ Climate: {crop['climate']}\n"
                    answer += f"💧 Water: {crop['water_requirement']}\n"
                    answer += f"🏆 Yield: {crop['yield']}\n"
                    answer += f"🗺️ Major States: {', '.join(crop['major_states'])}\n\n"
                    answer += f"**Best Practices:**\n"
                    for bp in crop["best_practices"]:
                        answer += f"  ✅ {bp}\n"
                    answer += f"\n**Suitable Soil:** {', '.join(crop['soil_type'])}\n"
                    answer += f"\n**Common Pests:** {', '.join(crop['pests'])}\n"
                    answer += f"**Common Diseases:** {', '.join(crop['diseases'])}"
                    return {"answer": answer, "data": crop, "sources": ["ICAR Crop Advisory", "Agriculture Knowledge Base"], "type": "crop_advice"}

        # General crop advice
        answer = "🌾 **Crop Advisory**\n\nPlease specify a crop name for detailed advice. I can help with:\n\n"
        for crop in self.crops[:10]:
            answer += f"  🌱 {crop['name']} ({crop['season']})\n"
        answer += "\nAsk me: 'Best practices for [crop name]'"
        return {"answer": answer, "data": [], "sources": ["ICAR Crop Advisory"], "type": "crop_advice"}

    def _handle_fertilizer(self, entities, query, dynamic_data=None):
        crop_name = entities.get("crop")
        if crop_name:
            for crop in self.crops:
                if crop_name.lower() == crop["name"].lower():
                    fert = crop.get("fertilizers", {})
                    answer = f"🧪 **Fertilizer Recommendation for {crop['name']}**\n\n"
                    answer += f"**Nutrient Requirements (per hectare):**\n"
                    answer += f"  🟢 Nitrogen (N): {fert.get('nitrogen', 'N/A')}\n"
                    answer += f"  🔵 Phosphorus (P): {fert.get('phosphorus', 'N/A')}\n"
                    answer += f"  🟠 Potassium (K): {fert.get('potassium', 'N/A')}\n"
                    answer += f"\n**Suitable Soil Types:** {', '.join(crop['soil_type'])}"
                    return {"answer": answer, "data": fert, "sources": ["ICAR Nutrient Management Guidelines"], "type": "fertilizer"}

        answer = "🧪 **Fertilizer Guidance**\n\nPlease specify a crop for detailed fertilizer recommendations.\nExample: 'What fertilizer for rice?' or 'Fertilizer schedule for wheat'"
        return {"answer": answer, "data": [], "sources": ["ICAR Guidelines"], "type": "fertilizer"}

    def _handle_pest_control(self, entities, query, dynamic_data=None):
        crop_name = entities.get("crop")
        query_lower = query.lower()
        results = []

        for pest in self.pests:
            name_match = pest["name"].lower() in query_lower
            crop_match = crop_name and any(crop_name.lower() in c.lower() for c in pest.get("crops", []))
            if name_match or crop_match:
                results.append(pest)

        if results:
            answer = ""
            for pest in results[:3]:
                answer += f"🐛 **{pest['name']}**\n"
                answer += f"Severity: {'🔴' if pest['severity'] in ['High','Very High'] else '🟡'} {pest['severity']}\n"
                answer += f"Affected Crops: {', '.join(pest.get('crops', []))}\n\n"
                answer += "**Symptoms:**\n"
                for s in pest.get("symptoms", []):
                    answer += f"  ⚠️ {s}\n"
                answer += "\n**Prevention:**\n"
                for p in pest.get("prevention", []):
                    answer += f"  🛡️ {p}\n"
                answer += "\n**Treatment:**\n"
                for t in pest.get("treatment", []):
                    answer += f"  💊 {t}\n"
                answer += "\n---\n"
            return {"answer": answer, "data": results, "sources": ["ICAR Pest Management Advisory"], "type": "pest_control"}

        if crop_name:
            for crop in self.crops:
                if crop_name.lower() == crop["name"].lower():
                    answer = f"🐛 **Pest & Disease Guide for {crop['name']}**\n\n"
                    answer += f"**Common Pests:** {', '.join(crop['pests'])}\n"
                    answer += f"**Common Diseases:** {', '.join(crop['diseases'])}\n\n"
                    answer += "Ask about a specific pest/disease for treatment details."
                    return {"answer": answer, "data": crop, "sources": ["ICAR Pest Management"], "type": "pest_control"}

        return {"answer": "🐛 Please specify a crop or pest name for pest control advice.\nExample: 'How to control stem borer in rice?' or 'Tomato diseases'", "data": [], "sources": ["ICAR"], "type": "pest_control"}

    def _handle_soil(self, entities, query, dynamic_data=None):
        soil_type = entities.get("soil_type")
        if soil_type:
            for soil in self.soil_types:
                if soil_type.lower() in soil["name"].lower():
                    nutrients = soil.get("nutrients", {})
                    answer = f"🏔️ **{soil['name']}**\n\n"
                    answer += f"📝 {soil['description']}\n\n"
                    answer += f"🎨 Color: {soil['color']}\n"
                    answer += f"📊 pH Range: {soil['ph_range']}\n"
                    answer += f"🗺️ Found in: {', '.join(soil['states'])}\n\n"
                    answer += f"**Nutrient Profile:**\n"
                    for n, v in nutrients.items():
                        answer += f"  • {n.title()}: {v}\n"
                    answer += f"\n**Suitable Crops:** {', '.join(soil['suitable_crops'])}\n\n"
                    answer += f"**Fertilizer Tips:**\n"
                    for tip in soil.get("fertilizer_recommendations", []):
                        answer += f"  ✅ {tip}\n"
                    return {"answer": answer, "data": soil, "sources": ["Soil Health Card Scheme Data", "ICAR Soil Science"], "type": "soil"}

        answer = "🏔️ **Soil Health Information**\n\nSelect a soil type for details:\n\n"
        for soil in self.soil_types:
            answer += f"  🔹 {soil['name']}\n"
        answer += "\nAsk: 'What crops grow in black soil?' or 'Red soil information'"
        return {"answer": answer, "data": [], "sources": ["ICAR Soil Science"], "type": "soil"}

    def _handle_scheme(self, entities, query, dynamic_data=None):
        scheme_name = entities.get("scheme")
        
        # Use RAG data if available
        if dynamic_data and "scheme" in dynamic_data:
            scheme = dynamic_data["scheme"]
            answer = f"🏛️ **{scheme['name']}**\n_{scheme.get('full_name', '')}_\n\n"
            answer += f"📝 {scheme.get('description', '')}\n\n"
            answer += f"**Eligibility:**\n"
            for e in scheme.get("eligibility", []):
                answer += f"  ✅ {e}\n"
            answer += f"\n**Benefits:**\n"
            for b in scheme.get("benefits", []):
                answer += f"  💰 {b}\n"
            answer += f"\n**How to Apply:** {scheme.get('how_to_apply', 'Visit nearest agriculture office')}\n"
            answer += f"🌐 Website: {scheme.get('website', 'N/A')}"
            return {"answer": answer, "data": scheme, "sources": ["Government of India", scheme.get("ministry", "")], "type": "scheme"}
        
        if scheme_name:
            for scheme in self.schemes:
                if scheme_name.lower() in scheme["name"].lower() or scheme_name.lower() in scheme.get("full_name", "").lower():
                    answer = f"🏛️ **{scheme['name']}**\n_{scheme.get('full_name', '')}_\n\n"
                    answer += f"📝 {scheme['description']}\n\n"
                    answer += f"**Eligibility:**\n"
                    for e in scheme.get("eligibility", []):
                        answer += f"  ✅ {e}\n"
                    answer += f"\n**Benefits:**\n"
                    for b in scheme.get("benefits", []):
                        answer += f"  💰 {b}\n"
                    answer += f"\n**How to Apply:** {scheme.get('how_to_apply', 'Visit nearest agriculture office')}\n"
                    answer += f"🌐 Website: {scheme.get('website', 'N/A')}"
                    return {"answer": answer, "data": scheme, "sources": ["Government of India", scheme.get("ministry", "")], "type": "scheme"}

        answer = "🏛️ **Government Schemes for Farmers**\n\n"
        for scheme in self.schemes:
            answer += f"  📋 **{scheme['name']}** - {scheme.get('category', '')}\n"
        answer += "\nAsk about any scheme for full details!"
        return {"answer": answer, "data": self.schemes, "sources": ["Government of India"], "type": "scheme"}

    def _handle_insurance(self, entities, query, dynamic_data=None):
        for scheme in self.schemes:
            if "bima" in scheme["name"].lower() or "insurance" in scheme["name"].lower():
                answer = f"🛡️ **{scheme['name']}**\n_{scheme.get('full_name', '')}_\n\n"
                answer += f"📝 {scheme['description']}\n\n"
                answer += f"**Eligibility:**\n"
                for e in scheme.get("eligibility", []):
                    answer += f"  ✅ {e}\n"
                answer += f"\n**Benefits:**\n"
                for b in scheme.get("benefits", []):
                    answer += f"  💰 {b}\n"
                answer += f"\n**How to Apply:** {scheme.get('how_to_apply', '')}\n"
                answer += f"🌐 {scheme.get('website', '')}"
                return {"answer": answer, "data": scheme, "sources": ["Government of India"], "type": "insurance"}

        return self._handle_scheme(entities, query, dynamic_data)

    def _handle_irrigation(self, entities, query, dynamic_data=None):
        crop_name = entities.get("crop")
        if crop_name:
            for crop in self.crops:
                if crop_name.lower() == crop["name"].lower():
                    answer = f"💧 **Irrigation Guide for {crop['name']}**\n\n"
                    answer += f"💧 Water Requirement: {crop['water_requirement']}\n\n"
                    answer += "For detailed irrigation methods, consider:\n"
                    answer += "  • Drip irrigation for water conservation\n"
                    answer += "  • Sprinkler for large-area coverage\n"
                    answer += "  • Flood irrigation for paddy fields\n\n"
                    answer += "Check **PM Krishi Sinchai Yojana** for irrigation subsidies!"
                    return {"answer": answer, "data": crop, "sources": ["ICAR Irrigation Guidelines"], "type": "irrigation"}

        return {"answer": "💧 **Irrigation Information**\n\nSpecify a crop for irrigation advice.\nAlso check PM Krishi Sinchai Yojana for subsidies on drip/sprinkler irrigation.", "data": [], "sources": ["ICAR"], "type": "irrigation"}

    def _handle_general(self, entities, query, dynamic_data=None):
        # Search knowledge base
        query_lower = query.lower()
        best_match = None
        best_score = 0

        for qa in self.knowledge:
            q = qa.get("question", "").lower()
            words = set(query_lower.split()) & set(q.split())
            score = len(words)
            if score > best_score:
                best_score = score
                best_match = qa

        if best_match and best_score >= 2:
            return {
                "answer": best_match["answer"],
                "data": best_match,
                "sources": best_match.get("sources", ["Agriculture Knowledge Base"]),
                "type": "knowledge_base"
            }

        answer = "🌾 **AgriGPT - Your Agriculture Assistant**\n\n"
        answer += "I can help you with:\n\n"
        answer += "  📊 **Market Prices** - 'Tomato price in Hyderabad'\n"
        answer += "  🌤️ **Weather** - 'Rainfall forecast for Bangalore'\n"
        answer += "  🌱 **Crop Advice** - 'Best practices for rice'\n"
        answer += "  🧪 **Fertilizers** - 'Fertilizer for wheat'\n"
        answer += "  🐛 **Pest Control** - 'How to control stem borer'\n"
        answer += "  🏔️ **Soil Health** - 'Crops for black soil'\n"
        answer += "  🏛️ **Govt Schemes** - 'PM Kisan details'\n"
        answer += "  🛡️ **Crop Insurance** - 'Fasal Bima Yojana'\n"
        answer += "  💧 **Irrigation** - 'Irrigation for sugarcane'\n\n"
        answer += "Please ask a specific agriculture question!"
        return {"answer": answer, "data": [], "sources": [], "type": "general"}
