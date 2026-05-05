#!/usr/bin/env python3
"""
Aidify MVP - Simple News and Crisis Tracker
No SQLite required - uses in-memory storage
"""

import os
import sys
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("🌍 AIDIFY MVP - Crisis News Tracker")
print("=" * 50)

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✓ Environment loaded")
except Exception as e:
    print(f"⚠️  Environment loading failed: {e}")

# Import required modules
try:
    import uvicorn
    from fastapi import FastAPI, Request, Query, HTTPException
    from fastapi.responses import HTMLResponse, RedirectResponse
    from fastapi.templating import Jinja2Templates
    from fastapi.staticfiles import StaticFiles
    import requests
    import pandas as pd
    print("✓ All imports successful")
except Exception as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

# Import our models and schemas
try:
    from models import (
        add_news_article, get_news_articles, add_email, 
        clear_news_articles, get_crisis_locations, add_crisis_location
    )
    from schemas import ChatRequest
    print("✓ Local modules imported")
except Exception as e:
    print(f"❌ Local import failed: {e}")
    sys.exit(1)

# Create FastAPI app
app = FastAPI(title="Aidify MVP", description="Crisis News and Donation Tracker")

# Mount static files and templates
try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
    templates = Jinja2Templates(directory="templates")
    print("✓ Static files and templates configured")
except Exception as e:
    print(f"⚠️  Static/template setup issue: {e}")

# Load donation links
try:
    donation_links = pd.read_csv("data/all_countries_verified_donation_links.csv", 
                                encoding='latin-1', index_col=0).to_dict()["Link"]
    print(f"✓ Loaded {len(donation_links)} donation links")
except Exception as e:
    print(f"⚠️  Donation links loading failed: {e}")
    donation_links = {}

# Simple news fetching function
def fetch_sample_news():
    """Fetch sample news or real news if API is available"""
    try:
        if os.environ.get("NEWS_API_KEY"):
            params = {
                "apiKey": os.environ["NEWS_API_KEY"],
                "q": "humanitarian crisis",
                "language": "en",
                "pageSize": 10
            }
            response = requests.get("https://newsapi.org/v2/everything", params=params)
            if response.status_code == 200:
                articles = response.json().get("articles", [])
                print(f"✓ Fetched {len(articles)} real news articles")
                return articles
    except Exception as e:
        print(f"⚠️  News API failed: {e}")
    
    # Return sample data if API fails
    sample_articles = [
        {
            "title": "Humanitarian Crisis in Sample Region",
            "description": "Sample crisis news for MVP demonstration",
            "url": "https://example.com/news1",
            "urlToImage": "https://via.placeholder.com/400x200?text=Crisis+News",
            "publishedAt": datetime.now().isoformat(),
            "source": {"name": "Sample News"}
        },
        {
            "title": "Emergency Aid Needed in Test Country",
            "description": "Another sample article showing crisis information",
            "url": "https://example.com/news2",
            "urlToImage": "https://via.placeholder.com/400x200?text=Emergency+Aid",
            "publishedAt": datetime.now().isoformat(),
            "source": {"name": "Test Source"}
        }
    ]
    print("✓ Using sample news data")
    return sample_articles

# Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    try:
        # Clear old articles and add fresh ones
        clear_news_articles()
        articles = fetch_sample_news()
        
        for article in articles:
            article_data = {
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "url": article.get("url", ""),
                "urlToImage": article.get("urlToImage", ""),
                "publishedAt": datetime.now().strftime('%d-%m-%Y'),
                "source": article.get("source", {}).get("name", "")
            }
            add_news_article(article_data)
        
        stored_articles = get_news_articles(limit=30)
        current_yr = datetime.now().strftime("%Y")
        
        return templates.TemplateResponse("index.html", {
            "request": request,
            "all_articles": stored_articles,
            "year": current_yr
        })
    except Exception as e:
        return HTMLResponse(f"""
        <h1>🌍 Aidify MVP</h1>
        <p>✅ Application is running!</p>
        <p>📰 News articles: {len(get_news_articles())}</p>
        <p>⚠️ Template error: {e}</p>
        <p><a href="/health">Check Health Status</a></p>
        """)

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "Aidify MVP is running",
        "storage": "in-memory",
        "articles_count": len(get_news_articles()),
        "donation_links": len(donation_links)
    }

@app.get("/search")
async def search_news(request: Request, country: str = Query(...)):
    try:
        # Filter articles by country or return all
        articles = get_news_articles(limit=30, country=country)
        return templates.TemplateResponse("search.html", {
            "request": request,
            "country": country,
            "hero_image": "https://via.placeholder.com/700x500?text=Crisis+in+" + country,
            "donation_link_hero": donation_links.get(country, "https://www.redcross.org/donate"),
            "all_articles": articles
        })
    except Exception as e:
        return RedirectResponse(url="/?country_error=true", status_code=303)

@app.get("/getmail")
async def get_mail(email: str = Query(...)):
    try:
        success = add_email(email)
        if success:
            return RedirectResponse(url="/?email_success=true", status_code=303)
        else:
            return RedirectResponse(url="/?error=true", status_code=303)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.get("/chat", response_class=HTMLResponse)
async def chat(request: Request):
    return templates.TemplateResponse("chat.html", {"request": request})

@app.post("/generate/")
async def generate_chat(data: ChatRequest):
    return {"response": "Hello! This is the Aidify MVP. Chat feature coming soon!"}

if __name__ == "__main__":
    print("\n🚀 Starting Aidify MVP Server...")
    print("📍 URL: http://localhost:8000")
    print("🔍 Health: http://localhost:8000/health")
    print("💬 Chat: http://localhost:8000/chat")
    print("\n" + "=" * 50)
    
    try:
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
    except Exception as e:
        print(f"❌ Server failed to start: {e}")
