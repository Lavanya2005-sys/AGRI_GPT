"""
AgriGPT Market API Module
Fetches live mandi prices from Agmarknet API
"""

import os
import requests
import json
from datetime import datetime, timedelta

# Agmarknet API configuration
AGMARKNET_BASE_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

def _get_api_key():
    """Get API key dynamically (env may be loaded after module import)."""
    return os.getenv('AGMARKNET_API_KEY', '')

# Fallback to local data if API fails
LOCAL_MARKET_FILE = os.path.join(os.path.dirname(__file__), '..', 'datasets', 'market_prices.json')


def get_market_prices(crop=None, state=None, district=None, limit=20):
    """
    Fetch market prices from Agmarknet API or fallback to local data.
    
    Args:
        crop: Crop name to filter (e.g., 'Tomato', 'Rice')
        state: State name to filter
        district: District name to filter
        limit: Maximum number of results
    
    Returns:
        dict: {'prices': [...], 'count': int, 'source': str}
    """
    print(f"[MarketAPI] Request: crop={crop}, state={state}, district={district}")
    
    # Try live API first if key is available
    api_key = _get_api_key()
    print(f"[MarketAPI] API key check: {'Valid' if api_key and api_key != 'your_agmarknet_api_key_here' else 'Invalid/Not set'}")
    
    if api_key and api_key != 'your_agmarknet_api_key_here':
        try:
            result = _fetch_from_api(crop, state, district, limit, api_key)
            print(f"[MarketAPI] Live API success: {result.get('count', 0)} records")
            return result
        except Exception as e:
            print(f"[MarketAPI] API fetch failed: {e}, using local data")
    else:
        print(f"[MarketAPI] No valid API key, using local data")
    
    # Fallback to local data
    return _fetch_from_local(crop, state, district, limit)


def _fetch_from_api(crop, state, district, limit, api_key):
    """Fetch data from Agmarknet API."""
    params = {
        "api-key": api_key,
        "format": "json",
        "limit": limit
    }
    
    # Add filters if provided
    if crop:
        params["filters[commodity]"] = crop.upper()
    if state:
        params["filters[state]"] = state.upper()
    if district:
        params["filters[district]"] = district.upper()
    
    response = requests.get(AGMARKNET_BASE_URL, params=params, timeout=10)
    response.raise_for_status()
    
    data = response.json()
    records = data.get('records', [])
    
    # Transform API response to our format
    prices = []
    for record in records:
        prices.append({
            "crop": record.get('commodity', 'Unknown'),
            "variety": record.get('variety', 'General'),
            "market": record.get('market', 'Unknown'),
            "state": record.get('state', 'Unknown'),
            "district": record.get('district', 'Unknown'),
            "min_price": float(record.get('min_price', 0) or 0),
            "max_price": float(record.get('max_price', 0) or 0),
            "modal_price": float(record.get('modal_price', 0) or 0),
            "unit": record.get('arrival_date', 'Quintal'),
            "date": record.get('arrival_date', datetime.now().strftime('%Y-%m-%d'))
        })
    
    return {
        "prices": prices,
        "count": len(prices),
        "source": "Agmarknet Live API"
    }


def _fetch_from_local(crop, state, district, limit):
    """Fetch data from local JSON file."""
    try:
        with open(LOCAL_MARKET_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[MarketAPI] Local data load failed: {e}")
        return {"prices": [], "count": 0, "source": "Error"}
    
    markets = data.get('markets', [])
    results = []
    
    for market in markets:
        state_match = not state or state.lower() in market.get('state', '').lower()
        district_match = not district or district.lower() in market.get('district', '').lower()
        
        if state_match and district_match:
            for crop_name, prices in market.get('crops', {}).items():
                if not crop or crop.lower() in crop_name.lower():
                    results.append({
                        "crop": crop_name,
                        "variety": prices.get('variety', 'General'),
                        "market": market.get('market', 'Unknown'),
                        "state": market.get('state', 'Unknown'),
                        "district": market.get('district', 'Unknown'),
                        "min_price": prices.get('min_price', 0),
                        "max_price": prices.get('max_price', 0),
                        "modal_price": prices.get('modal_price', 0),
                        "unit": prices.get('unit', 'Quintal'),
                        "date": prices.get('date', datetime.now().strftime('%Y-%m-%d'))
                    })
    
    # Limit results
    results = results[:limit]
    
    return {
        "prices": results,
        "count": len(results),
        "source": "Local Database"
    }


def get_price_trends(crop, days=7):
    """
    Get price trends for a specific crop over time.
    
    Args:
        crop: Crop name
        days: Number of days of history
    
    Returns:
        dict: {'trends': [...], 'average': float}
    """
    # For now, return mock trend data
    # In production, this would query historical data
    return {
        "trends": [
            {"date": (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d'), 
             "price": 2000 + (i * 50)} for i in range(days)
        ],
        "average": 2200,
        "trend": "increasing"
    }


def search_markets(query):
    """
    Search markets by name, state, or district.
    
    Args:
        query: Search string
    
    Returns:
        list: Matching markets
    """
    try:
        with open(LOCAL_MARKET_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        return []
    
    markets = data.get('markets', [])
    results = []
    
    query_lower = query.lower()
    for market in markets:
        if (query_lower in market.get('market', '').lower() or
            query_lower in market.get('state', '').lower() or
            query_lower in market.get('district', '').lower()):
            results.append(market)
    
    return results
