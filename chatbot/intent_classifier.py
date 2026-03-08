"""
Intent Classifier for AgriGPT AI Assistant
Classifies user queries into agriculture-related categories using keyword-based NLP.
Supports English, Hindi, and Telugu keywords.
"""

class IntentClassifier:
    """Classifies user queries into agriculture-related intent categories."""

    def __init__(self):
        self.intent_keywords = {
            "market_price": {
                "en": ["price", "rate", "mandi", "market", "cost", "sell", "buy", "trading", "wholesale", "retail", "quintal", "kg", "per kg", "apmc", "agmarknet"],
                "hi": ["भाव", "दाम", "मंडी", "बाजार", "कीमत", "रेट", "बिक्री", "थोक"],
                "te": ["ధర", "మార్కెట్", "మండి", "రేటు", "అమ్మకం", "బజార్"]
            },
            "weather": {
                "en": ["weather", "rain", "rainfall", "temperature", "humidity", "forecast", "monsoon", "climate", "storm", "drought", "flood", "season", "cloud", "wind"],
                "hi": ["मौसम", "बारिश", "वर्षा", "तापमान", "नमी", "पूर्वानुमान", "मानसून", "बाढ़", "सूखा", "आंधी"],
                "te": ["వాతావరణం", "వర్షం", "ఉష్ణోగ్రత", "తేమ", "వరద", "కరువు", "రుతుపవనాలు"]
            },
            "crop_advice": {
                "en": ["crop", "grow", "plant", "seed", "sow", "harvest", "cultivation", "variety", "hybrid", "season", "kharif", "rabi", "yield", "production", "best crop", "which crop", "farming", "agriculture"],
                "hi": ["फसल", "उगाना", "बोना", "बीज", "खेती", "उपज", "किस्म", "कटाई", "खरीफ", "रबी"],
                "te": ["పంట", "సాగు", "విత్తనం", "దిగుబడి", "రకం", "ఖరీఫ్", "రబీ", "కోత"]
            },
            "fertilizer": {
                "en": ["fertilizer", "nutrient", "nitrogen", "phosphorus", "potassium", "urea", "dap", "npk", "manure", "compost", "organic", "chemical", "bio-fertilizer", "micronutrient", "zinc", "boron"],
                "hi": ["खाद", "उर्वरक", "यूरिया", "डीएपी", "जैविक", "रासायनिक", "पोषक", "नाइट्रोजन"],
                "te": ["ఎరువు", "యూరియా", "డీఏపీ", "సేంద్రీయ", "రసాయన", "పోషకం"]
            },
            "pest_control": {
                "en": ["pest", "insect", "disease", "fungus", "virus", "worm", "borer", "blight", "rot", "wilt", "mildew", "aphid", "spray", "pesticide", "insecticide", "fungicide", "control", "attack", "damage", "symptom"],
                "hi": ["कीट", "रोग", "बीमारी", "फफूंद", "कीटनाशक", "छिड़काव", "सड़न", "झुलसा", "दवाई"],
                "te": ["పురుగు", "తెగులు", "వ్యాధి", "పూచి", "మందు", "చీడ", "పిచికారి"]
            },
            "soil": {
                "en": ["soil", "land", "earth", "clay", "sandy", "loam", "alluvial", "laterite", "red soil", "black soil", "ph", "organic matter", "soil health", "soil type", "soil test"],
                "hi": ["मिट्टी", "भूमि", "मृदा", "काली मिट्टी", "लाल मिट्टी", "दोमट", "जलोढ़"],
                "te": ["నేల", "మట్టి", "భూమి", "నల్ల నేల", "ఎర్ర నేల"]
            },
            "scheme": {
                "en": ["scheme", "subsidy", "government", "policy", "pm kisan", "fasal bima", "insurance", "loan", "credit", "kisan", "yojana", "mission", "pradhan mantri", "benefit", "registration", "apply", "grant"],
                "hi": ["योजना", "सब्सिडी", "सरकारी", "किसान", "बीमा", "ऋण", "लोन", "अनुदान", "पंजीकरण"],
                "te": ["పథకం", "సబ్సిడీ", "ప్రభుత్వ", "రైతు", "బీమా", "రుణం", "యోజన"]
            },
            "insurance": {
                "en": ["insurance", "fasal bima", "crop insurance", "claim", "premium", "coverage", "crop loss", "natural calamity", "pmfby"],
                "hi": ["बीमा", "फसल बीमा", "दावा", "प्रीमियम", "मुआवजा", "क्षतिपूर्ति"],
                "te": ["బీమా", "పంట బీమా", "క్లెయిమ్", "ప్రీమియం", "నష్టపరిహారం"]
            },
            "irrigation": {
                "en": ["irrigation", "water", "drip", "sprinkler", "canal", "bore well", "pump", "watering", "flood irrigation", "micro irrigation"],
                "hi": ["सिंचाई", "पानी", "ड्रिप", "स्प्रिंकलर", "नहर", "बोरवेल", "पंप"],
                "te": ["నీటిపారుదల", "నీరు", "డ్రిప్", "స్ప్రింక్లర్", "కాలువ", "బోరు"]
            }
        }

        self.intent_priority = [
            "market_price", "weather", "pest_control", "fertilizer",
            "soil", "scheme", "insurance", "irrigation", "crop_advice"
        ]

    def classify(self, query):
        """
        Classify a user query into an intent category.

        Args:
            query: The user's question string.

        Returns:
            dict with 'intent', 'confidence', and 'matched_keywords'
        """
        query_lower = query.lower().strip()
        scores = {}

        for intent, lang_keywords in self.intent_keywords.items():
            matched = []
            for lang, keywords in lang_keywords.items():
                for keyword in keywords:
                    if keyword in query_lower:
                        matched.append(keyword)

            if matched:
                # Weight by number and specificity of matches
                score = len(matched)
                # Boost for longer keyword matches (more specific)
                score += sum(len(k.split()) - 1 for k in matched) * 0.5
                scores[intent] = {"score": score, "matched": matched}

        # Check if query is just a crop name (for crop advice)
        crop_names = self._get_crop_names()
        if query_lower in crop_names:
            scores["crop_advice"] = {"score": 2, "matched": [query_lower]}

        if not scores:
            return {
                "intent": "general",
                "confidence": 0.3,
                "matched_keywords": []
            }

        # Sort by score and return highest
        best_intent = max(scores, key=lambda k: scores[k]["score"])
        best_score = scores[best_intent]["score"]

        # Normalize confidence (0.5 to 1.0 based on matches)
        confidence = min(0.5 + (best_score * 0.1), 1.0)

        return {
            "intent": best_intent,
            "confidence": round(confidence, 2),
            "matched_keywords": scores[best_intent]["matched"]
        }

    def _get_crop_names(self):
        """Get list of common crop names for intent detection."""
        return [
            'rice', 'wheat', 'tomato', 'cotton', 'maize', 'sugarcane',
            'onion', 'potato', 'groundnut', 'soybean', 'mustard', 'chilli',
            'turmeric', 'banana', 'mango', 'chickpea', 'pigeon pea', 'gram',
            'bajra', 'jowar', 'ragi', 'barley', 'oats', 'sunflower',
            'sesame', 'castor', 'coconut', 'arecanut', 'coffee', 'tea',
            'pepper', 'cardamom', 'ginger', 'garlic', 'coriander', 'cumin',
            'fenugreek', 'spinach', 'cauliflower', 'cabbage', 'brinjal',
            'okra', 'bottle gourd', 'bitter gourd', 'ridge gourd', 'pumpkin',
            'watermelon', 'muskmelon', 'papaya', 'pomegranate', 'guava',
            'sapota', 'grapes', 'orange', 'sweet lime', 'lemon', 'apple',
            'pear', 'peach', 'plum', 'apricot', 'strawberry', 'blueberry',
            # Hindi names
            'चावल', 'गेहूं', 'टमाटर', 'कपास', 'मक्का', 'गन्ना',
            'प्याज', 'आलू', 'मूंगफली', 'सोयाबीन', 'सरसों', 'मिर्च',
            'हल्दी', 'केला', 'आम', 'चना', 'अरहर', 'बाजरा',
            # Telugu names
            'వరి', 'గోధుమ', 'టమాటా', 'పత్తి', 'మొక్కజొన్న', 'చెరకు',
            'ఉల్లిపాయ', 'బంగాళాదుంప', 'వేరుశనగ', 'సోయాబీన్', 'ఆవాలు', 'మిర్చి',
            'పసుపు', 'అరటి', 'మామిడి', 'శనగ', 'కంది', 'సజ్జ'
        ]

    def get_all_intents(self, query):
        """Get all matching intents sorted by confidence."""
        query_lower = query.lower().strip()
        results = []

        for intent, lang_keywords in self.intent_keywords.items():
            matched = []
            for lang, keywords in lang_keywords.items():
                for keyword in keywords:
                    if keyword in query_lower:
                        matched.append(keyword)
            if matched:
                score = len(matched) + sum(len(k.split()) - 1 for k in matched) * 0.5
                confidence = min(0.5 + (score * 0.1), 1.0)
                results.append({
                    "intent": intent,
                    "confidence": round(confidence, 2),
                    "matched_keywords": matched
                })

        results.sort(key=lambda x: x["confidence"], reverse=True)
        return results if results else [{"intent": "general", "confidence": 0.3, "matched_keywords": []}]
