"""
Expert-Level Enhancements for Production Lead Generation System
"""

# 1. INTELLIGENT QUERY OPTIMIZATION
ENHANCED_SEARCH_STRATEGIES = {
    "primary_queries": [
        # More specific email-targeted queries
        '"life coach" AND "gmail.com" AND ("Canada" OR "Toronto")',
        '"business coach" AND "contact" AND ("@gmail" OR "@yahoo") AND "Canada"',
        '"wellness coach" AND "email" AND "Toronto"',
    ],
    "fallback_queries": [
        # Broader queries for more results
        '"coach" AND "Canada" AND ("contact" OR "about")',
        '"coaching services" AND "Toronto" AND "professional"',
    ]
}

# 2. ADVANCED RATE LIMITING & CIRCUIT BREAKER
RATE_LIMITING_CONFIG = {
    "requests_per_minute": 10,
    "burst_allowance": 3,
    "circuit_breaker_failure_threshold": 5,
    "circuit_breaker_recovery_time": 300,  # 5 minutes
    "adaptive_delays": {
        "success": (2, 5),      # 2-5 seconds on success
        "warning": (10, 20),    # 10-20 seconds on warnings
        "error": (60, 120),     # 1-2 minutes on errors
        "captcha": (300, 600)   # 5-10 minutes on CAPTCHA
    }
}

# 3. PROXY ROTATION & IP MANAGEMENT
PROXY_STRATEGIES = {
    "residential_pools": ["brightdata", "smartproxy", "oxylabs"],
    "rotation_frequency": "per_page",  # or "per_search", "per_session"
    "ip_warmup": True,
    "geolocation_targeting": ["CA", "US"],
    "user_agent_rotation": True
}

# 4. ENHANCED DATA EXTRACTION
AI_ENHANCEMENT_STRATEGIES = {
    "multi_model_validation": {
        "primary": "deepseek",
        "secondary": "openai-gpt-4",  # For validation
        "consensus_threshold": 0.8
    },
    "extraction_confidence_scoring": True,
    "field_specific_prompts": {
        "email": "Focus specifically on finding email addresses",
        "phone": "Look for phone numbers with country codes",
        "social": "Identify social media handles and profile URLs"
    }
}

# 5. RESULT QUALITY SCORING
QUALITY_METRICS = {
    "lead_score_factors": {
        "has_email": 40,
        "has_phone": 25,
        "has_social": 15,
        "has_website": 10,
        "location_relevance": 10
    },
    "minimum_quality_threshold": 60,
    "premium_lead_threshold": 80
}

# 6. ADVANCED MONITORING & ANALYTICS
MONITORING_CONFIG = {
    "success_rate_tracking": True,
    "performance_metrics": ["leads_per_hour", "cost_per_lead", "quality_score"],
    "alert_thresholds": {
        "success_rate_below": 70,
        "cost_per_lead_above": 0.50,
        "captcha_rate_above": 10
    },
    "dashboard_updates": "real_time"
}

# 7. COMPLIANCE & ETHICS
COMPLIANCE_FEATURES = {
    "gdpr_compliance": True,
    "data_retention_policy": "30_days",
    "opt_out_mechanisms": True,
    "audit_logging": True,
    "rate_limiting_respect": True
}
