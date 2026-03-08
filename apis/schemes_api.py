"""
AgriGPT Schemes API Module
Fetches government scheme information
"""

import os
import json
from datetime import datetime

# Local schemes data file
LOCAL_SCHEMES_FILE = os.path.join(os.path.dirname(__file__), '..', 'datasets', 'schemes.json')


def get_all_schemes(category=None, search=None):
    """
    Get all government schemes with optional filtering.
    
    Args:
        category: Filter by category (e.g., 'Income Support', 'Crop Insurance')
        search: Search string for scheme name or description
    
    Returns:
        dict: {'schemes': [...], 'count': int}
    """
    try:
        with open(LOCAL_SCHEMES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[SchemesAPI] Failed to load schemes: {e}")
        return {"schemes": [], "count": 0, "error": str(e)}
    
    schemes = data.get('schemes', [])
    
    # Apply category filter
    if category:
        schemes = [s for s in schemes if category.lower() in s.get('category', '').lower()]
    
    # Apply search filter
    if search:
        search_lower = search.lower()
        schemes = [
            s for s in schemes 
            if (search_lower in s.get('name', '').lower() or
                search_lower in s.get('full_name', '').lower() or
                search_lower in s.get('description', '').lower())
        ]
    
    return {
        "schemes": schemes,
        "count": len(schemes),
        "source": "Government of India",
        "last_updated": datetime.now().strftime('%Y-%m-%d')
    }


def get_scheme_by_name(name):
    """
    Get detailed information about a specific scheme.
    
    Args:
        name: Scheme name or short code
    
    Returns:
        dict: Scheme details or None
    """
    try:
        with open(LOCAL_SCHEMES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[SchemesAPI] Failed to load schemes: {e}")
        return None
    
    schemes = data.get('schemes', [])
    
    for scheme in schemes:
        if (name.lower() in scheme.get('name', '').lower() or
            name.lower() in scheme.get('full_name', '').lower()):
            return scheme
    
    return None


def get_schemes_by_category():
    """
    Group schemes by category.
    
    Returns:
        dict: Categories with their schemes
    """
    try:
        with open(LOCAL_SCHEMES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[SchemesAPI] Failed to load schemes: {e}")
        return {}
    
    schemes = data.get('schemes', [])
    categories = {}
    
    for scheme in schemes:
        category = scheme.get('category', 'Other')
        if category not in categories:
            categories[category] = []
        categories[category].append(scheme)
    
    return categories


def get_eligibility_criteria(scheme_name):
    """
    Get eligibility criteria for a specific scheme.
    
    Args:
        scheme_name: Name of the scheme
    
    Returns:
        list: Eligibility criteria
    """
    scheme = get_scheme_by_name(scheme_name)
    if scheme:
        return scheme.get('eligibility', [])
    return []


def get_application_process(scheme_name):
    """
    Get application process for a specific scheme.
    
    Args:
        scheme_name: Name of the scheme
    
    Returns:
        dict: Application process details
    """
    scheme = get_scheme_by_name(scheme_name)
    if scheme:
        return {
            "how_to_apply": scheme.get('how_to_apply', ''),
            "documents_required": scheme.get('documents', []),
            "website": scheme.get('website', ''),
            "helpline": scheme.get('helpline', '')
        }
    return {}


def search_schemes(query):
    """
    Search schemes by any keyword.
    
    Args:
        query: Search query
    
    Returns:
        list: Matching schemes
    """
    try:
        with open(LOCAL_SCHEMES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[SchemesAPI] Failed to load schemes: {e}")
        return []
    
    schemes = data.get('schemes', [])
    query_lower = query.lower()
    
    results = []
    for scheme in schemes:
        # Search in multiple fields
        searchable_text = ' '.join([
            scheme.get('name', ''),
            scheme.get('full_name', ''),
            scheme.get('description', ''),
            scheme.get('category', ''),
            ' '.join(scheme.get('benefits', [])),
            ' '.join(scheme.get('eligibility', []))
        ]).lower()
        
        if query_lower in searchable_text:
            results.append(scheme)
    
    return results


def get_scheme_summary(scheme_name, lang='en'):
    """
    Get a brief summary of a scheme for chat responses.
    
    Args:
        scheme_name: Name of the scheme
        lang: Language code (en, hi, te)
    
    Returns:
        str: Formatted summary
    """
    scheme = get_scheme_by_name(scheme_name)
    if not scheme:
        return None
    
    name = scheme.get('name', '')
    full_name = scheme.get('full_name', '')
    description = scheme.get('description', '')
    benefits = scheme.get('benefits', [])
    eligibility = scheme.get('eligibility', [])
    website = scheme.get('website', '')
    
    # Format summary
    summary_parts = [
        f"📋 **{name}**",
        f"_{full_name}_\n" if full_name else "",
        f"{description}\n" if description else "",
    ]
    
    if benefits:
        summary_parts.append("💰 **Key Benefits:**")
        for benefit in benefits[:3]:  # Top 3 benefits
            summary_parts.append(f"  • {benefit}")
        summary_parts.append("")
    
    if eligibility:
        summary_parts.append("✅ **Eligibility:**")
        for criterion in eligibility[:2]:  # Top 2 criteria
            summary_parts.append(f"  • {criterion}")
        summary_parts.append("")
    
    if website:
        summary_parts.append(f"🌐 **More Info:** {website}")
    
    return '\n'.join(filter(None, summary_parts))


def get_related_schemes(crop=None, category=None):
    """
    Get schemes related to a specific crop or category.
    
    Args:
        crop: Crop name
        category: Scheme category
    
    Returns:
        list: Related schemes
    """
    try:
        with open(LOCAL_SCHEMES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[SchemesAPI] Failed to load schemes: {e}")
        return []
    
    schemes = data.get('schemes', [])
    
    # Filter by category first
    if category:
        schemes = [s for s in schemes if category.lower() in s.get('category', '').lower()]
    
    # If crop specified, search in description and benefits
    if crop:
        crop_lower = crop.lower()
        related = []
        for scheme in schemes:
            text = ' '.join([
                scheme.get('description', ''),
                ' '.join(scheme.get('benefits', [])),
                ' '.join(scheme.get('crops_covered', []))
            ]).lower()
            if crop_lower in text:
                related.append(scheme)
        return related
    
    return schemes
