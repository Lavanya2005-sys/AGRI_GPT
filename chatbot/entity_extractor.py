"""
Entity Extractor for AgriGPT AI Assistant
Extracts entities (crop, location, date, soil type, scheme) from user queries.
"""

import re
import json
import os

class EntityExtractor:
    """Extracts agriculture-related entities from user queries."""

    def __init__(self, data_dir=None):
        if data_dir is None:
            data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'datasets')
        self.data_dir = data_dir
        self._load_entity_lists()

    def _load_entity_lists(self):
        """Load entity reference lists from datasets."""
        # Crop names
        self.crop_names = []
        try:
            with open(os.path.join(self.data_dir, 'crops.json'), 'r', encoding='utf-8') as f:
                data = json.load(f)
                for crop in data.get('crops', []):
                    self.crop_names.append(crop['name'].lower())
                    if 'name_hi' in crop:
                        self.crop_names.append(crop['name_hi'])
                    if 'name_te' in crop:
                        self.crop_names.append(crop['name_te'])
        except Exception:
            self.crop_names = ['rice', 'wheat', 'tomato', 'cotton', 'maize', 'sugarcane',
                             'onion', 'potato', 'groundnut', 'soybean', 'mustard', 'chilli',
                             'turmeric', 'banana', 'mango', 'chickpea', 'pigeon pea']

        # Indian states and major cities/districts
        self.locations = {
            "andhra pradesh": "Andhra Pradesh", "ap": "Andhra Pradesh",
            "telangana": "Telangana", "ts": "Telangana",
            "karnataka": "Karnataka", "maharashtra": "Maharashtra",
            "gujarat": "Gujarat", "rajasthan": "Rajasthan",
            "uttar pradesh": "Uttar Pradesh", "up": "Uttar Pradesh",
            "punjab": "Punjab", "haryana": "Haryana",
            "tamil nadu": "Tamil Nadu", "tn": "Tamil Nadu",
            "west bengal": "West Bengal", "wb": "West Bengal",
            "madhya pradesh": "Madhya Pradesh", "mp": "Madhya Pradesh",
            "bihar": "Bihar", "odisha": "Odisha",
            "kerala": "Kerala", "assam": "Assam",
            "jharkhand": "Jharkhand", "chhattisgarh": "Chhattisgarh",
            "uttarakhand": "Uttarakhand",
            # Major cities / markets
            "hyderabad": "Hyderabad", "bangalore": "Bangalore", "bengaluru": "Bangalore",
            "mumbai": "Mumbai", "pune": "Pune", "nashik": "Nashik", "nagpur": "Nagpur",
            "chennai": "Chennai", "kolkata": "Kolkata", "delhi": "Delhi",
            "lucknow": "Lucknow", "agra": "Agra", "jaipur": "Jaipur",
            "ahmedabad": "Ahmedabad", "rajkot": "Rajkot",
            "ludhiana": "Ludhiana", "karnal": "Karnal",
            "indore": "Indore", "patna": "Patna",
            "vijayawada": "Vijayawada", "guntur": "Guntur",
            "warangal": "Warangal", "nizamabad": "Nizamabad",
            "hubli": "Hubli", "koyambedu": "Koyambedu"
        }

        # Soil types
        self.soil_types = {
            "alluvial": "Alluvial Soil", "black soil": "Black Soil", "black": "Black Soil",
            "regur": "Black Soil", "red soil": "Red Soil", "red": "Red Soil",
            "laterite": "Laterite Soil", "sandy": "Sandy Soil", "sandy soil": "Sandy Soil",
            "loamy": "Loamy Soil", "loam": "Loamy Soil", "clay": "Clay Soil",
            "clay soil": "Clay Soil",
            "काली मिट्टी": "Black Soil", "लाल मिट्टी": "Red Soil",
            "दोमट": "Loamy Soil", "जलोढ़": "Alluvial Soil",
            "నల్ల నేల": "Black Soil", "ఎర్ర నేల": "Red Soil"
        }

        # Scheme names
        self.scheme_names = {
            "pm kisan": "PM-KISAN", "pm-kisan": "PM-KISAN", "kisan samman": "PM-KISAN",
            "fasal bima": "PM Fasal Bima Yojana", "pmfby": "PM Fasal Bima Yojana",
            "crop insurance": "PM Fasal Bima Yojana", "फसल बीमा": "PM Fasal Bima Yojana",
            "soil health card": "Soil Health Card Scheme", "soil health": "Soil Health Card Scheme",
            "kisan credit card": "Kisan Credit Card", "kcc": "Kisan Credit Card",
            "krishi sinchai": "PM Krishi Sinchai Yojana", "pmksy": "PM Krishi Sinchai Yojana",
            "e-nam": "e-NAM", "enam": "e-NAM", "national agriculture market": "e-NAM",
            "organic farming": "Paramparagat Krishi Vikas Yojana",
            "agriculture infrastructure": "Agriculture Infrastructure Fund",
            "rkvy": "RKVY-RAFTAAR", "rashtriya krishi": "RKVY-RAFTAAR",
            "farm machinery": "Sub-Mission on Agricultural Mechanization",
            "horticulture": "National Horticulture Mission",
            "food security": "National Food Security Mission"
        }

    def extract(self, query):
        """
        Extract all entities from a query.

        Returns:
            dict with 'crop', 'location', 'state', 'soil_type', 'scheme', 'date_ref'
        """
        query_lower = query.lower().strip()
        entities = {
            "crop": None,
            "location": None,
            "state": None,
            "soil_type": None,
            "scheme": None,
            "date_ref": None
        }

        # Extract crop
        for crop in sorted(self.crop_names, key=len, reverse=True):
            if crop in query_lower:
                entities["crop"] = crop.title() if crop.isascii() else crop
                break

        # Extract location
        for loc_key, loc_val in sorted(self.locations.items(), key=lambda x: len(x[0]), reverse=True):
            if loc_key in query_lower:
                entities["location"] = loc_val
                # Try to determine state from city
                city_to_state = {
                    "Hyderabad": "Telangana", "Warangal": "Telangana", "Nizamabad": "Telangana",
                    "Bangalore": "Karnataka", "Hubli": "Karnataka",
                    "Chennai": "Tamil Nadu", "Koyambedu": "Tamil Nadu",
                    "Mumbai": "Maharashtra", "Pune": "Maharashtra", "Nashik": "Maharashtra", "Nagpur": "Maharashtra",
                    "Kolkata": "West Bengal", "Delhi": "Delhi",
                    "Lucknow": "Uttar Pradesh", "Agra": "Uttar Pradesh",
                    "Jaipur": "Rajasthan", "Ahmedabad": "Gujarat", "Rajkot": "Gujarat",
                    "Ludhiana": "Punjab", "Karnal": "Haryana",
                    "Indore": "Madhya Pradesh", "Patna": "Bihar",
                    "Vijayawada": "Andhra Pradesh", "Guntur": "Andhra Pradesh"
                }
                if loc_val in city_to_state:
                    entities["state"] = city_to_state[loc_val]
                else:
                    entities["state"] = loc_val
                break

        # Extract soil type
        for soil_key, soil_val in sorted(self.soil_types.items(), key=lambda x: len(x[0]), reverse=True):
            if soil_key in query_lower:
                entities["soil_type"] = soil_val
                break

        # Extract scheme
        for scheme_key, scheme_val in sorted(self.scheme_names.items(), key=lambda x: len(x[0]), reverse=True):
            if scheme_key in query_lower:
                entities["scheme"] = scheme_val
                break

        # Extract date reference
        date_patterns = {
            "today": "today", "tomorrow": "tomorrow", "this week": "this_week",
            "next week": "next_week", "this month": "this_month",
            "आज": "today", "कल": "tomorrow", "इस हफ्ते": "this_week",
            "ఈ రోజు": "today", "రేపు": "tomorrow", "ఈ వారం": "this_week"
        }
        for date_key, date_val in date_patterns.items():
            if date_key in query_lower:
                entities["date_ref"] = date_val
                break

        return entities
