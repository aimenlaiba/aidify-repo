# In-memory storage for MVP (no SQLite required)
from datetime import datetime
from typing import List, Dict, Optional
import uuid

# In-memory storage
news_articles: List[Dict] = []
user_emails: List[Dict] = []
crisis_locations: List[Dict] = []

class NewsArticle:
    def __init__(self, title: str, description: str = "", content: str = "",
                 url: str = "", link: str = "", urlToImage: str = "",
                 publishedAt: str = "", country: str = "", source: str = ""):
        self.id = str(uuid.uuid4())
        self.title = title
        self.description = description
        self.content = content
        self.url = url
        self.link = link
        self.urlToImage = urlToImage
        self.publishedAt = publishedAt
        self.country = country
        self.source = source
        self.created_at = datetime.utcnow()
        self.is_active = True

class AddEmail:
    def __init__(self, email: str):
        self.id = str(uuid.uuid4())
        self.email = email
        self.subscribed_at = datetime.utcnow()
        self.is_active = True

class CrisisLocation:
    def __init__(self, country: str, latitude: str = "", longitude: str = "",
                 crisis_type: str = "", description: str = "", image_url: str = "",
                 donation_link: str = ""):
        self.id = str(uuid.uuid4())
        self.country = country
        self.latitude = latitude
        self.longitude = longitude
        self.crisis_type = crisis_type
        self.description = description
        self.image_url = image_url
        self.donation_link = donation_link
        self.last_updated = datetime.utcnow()
        self.is_active = True

# Helper functions for in-memory operations
def add_news_article(article_data: dict) -> NewsArticle:
    """Add news article to in-memory storage"""
    article = NewsArticle(**article_data)
    news_articles.append(article.__dict__)
    return article

def get_news_articles(limit: int = 30, country: str = None) -> List[Dict]:
    """Get news articles from in-memory storage"""
    articles = news_articles
    if country:
        articles = [a for a in articles if a.get('country', '').lower() == country.lower()]
    return articles[:limit]

def add_email(email: str) -> bool:
    """Add email to in-memory storage"""
    # Check if email already exists
    if any(e['email'] == email for e in user_emails):
        return False

    email_obj = AddEmail(email)
    user_emails.append(email_obj.__dict__)
    return True

def clear_news_articles():
    """Clear all news articles"""
    global news_articles
    news_articles = []

def get_crisis_locations() -> List[Dict]:
    """Get crisis locations from in-memory storage"""
    return crisis_locations

def add_crisis_location(location_data: dict) -> CrisisLocation:
    """Add crisis location to in-memory storage"""
    location = CrisisLocation(**location_data)
    crisis_locations.append(location.__dict__)
    return location

print("✓ In-memory storage initialized successfully")
