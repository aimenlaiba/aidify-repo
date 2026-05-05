#!/usr/bin/env python3

import os
import sys

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("🚀 Starting Aidify MVP Test...")

try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✓ Environment variables loaded")
except Exception as e:
    print(f"✗ Failed to load environment: {e}")

try:
    from fastapi import FastAPI, Request
    from fastapi.responses import HTMLResponse
    from fastapi.templating import Jinja2Templates
    from fastapi.staticfiles import StaticFiles
    print("✓ FastAPI imports successful")
except Exception as e:
    print(f"✗ FastAPI import failed: {e}")
    sys.exit(1)

try:
    from models import get_news_articles, add_news_article
    from schemas import NewsArticle as PydanticNewsArticle
    print("✓ In-memory models imported")
except Exception as e:
    print(f"✗ Models import failed: {e}")
    sys.exit(1)

# Create minimal FastAPI app
app = FastAPI(title="Aidify MVP", description="Testing Aidify MVP application")

# Mount static files
try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
    print("✓ Static files mounted")
except Exception as e:
    print(f"✗ Failed to mount static files: {e}")

# Setup templates
try:
    templates = Jinja2Templates(directory="templates")
    print("✓ Templates configured")
except Exception as e:
    print(f"✗ Failed to configure templates: {e}")

# Test in-memory storage
def test_storage():
    try:
        # Add a test article
        test_article = {
            "title": "Test Crisis News",
            "description": "This is a test article for MVP",
            "url": "https://example.com",
            "publishedAt": "2025-01-18"
        }
        add_news_article(test_article)

        # Get articles
        articles = get_news_articles(limit=5)
        print(f"✓ In-memory storage working. Found {len(articles)} articles.")
        return True
    except Exception as e:
        print(f"✗ Storage test failed: {e}")
        return False

# Simple test route
@app.get("/", response_class=HTMLResponse)
async def test_home(request: Request):
    try:
        articles = get_news_articles(limit=10)
        return templates.TemplateResponse("index.html", {
            "request": request,
            "all_articles": articles,
            "year": "2025"
        })
    except Exception as e:
        return HTMLResponse(f"<h1>Aidify MVP Running!</h1><p>Articles: {len(get_news_articles())}</p><p>Error: {e}</p>")

@app.get("/health")
async def health_check():
    storage_status = test_storage()
    return {
        "status": "healthy" if storage_status else "unhealthy",
        "storage": "working" if storage_status else "failed",
        "message": "Aidify MVP is running with in-memory storage"
    }

if __name__ == "__main__":
    print("\n" + "="*50)
    print("AIDIFY MVP DEPENDENCY CHECK")
    print("="*50)

    # Test storage
    test_storage()

    print("\n" + "="*50)
    print("STARTING MVP SERVER")
    print("="*50)

    try:
        import uvicorn
        print("🌐 Starting server on http://localhost:8000")
        print("🔍 Visit http://localhost:8000/health for health check")
        print("📰 Visit http://localhost:8000 for news")
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
    except Exception as e:
        print(f"✗ Failed to start server: {e}")
