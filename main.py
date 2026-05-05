import os
import re
import time
import ssl
import json
import logging
import smtplib

import schedule
import requests
import uvicorn
import pandas as pd
from pprint import pprint
from datetime import datetime
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv()

from schemas import NewsArticle as PydanticNewsArticle, ChatRequest, HealthCheck
from models import (
    add_news_article, get_news_articles, add_email, clear_news_articles,
    get_crisis_locations, add_crisis_location
)

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from fastapi import FastAPI, Request, Depends, Query, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
# Load donation links with error handling
try:
    donation_links = pd.read_csv("data/all_countries_verified_donation_links.csv", encoding='latin-1', index_col=0).to_dict()["Link"]
    print(f"✓ Loaded {len(donation_links)} donation links")
except Exception as e:
    print(f"✗ Failed to load donation links: {e}")
    donation_links = {}

# No database dependency needed for in-memory storage


def fetch_news_from_api(country=None):
    params = {
        "apiKey": os.environ["NEWS_API_KEY"],
        "q": f"({country} AND (humanitarian+crisis -political+crisis -financial+crisis -president -movie -twitter))"
            if country else
                "humanitarian+crisis -political+crisis -financial+crisis -human+rights -president -movie -TV -twitter",
        "searchln": "title,description,content",
        "excludeDomains": "lifesciencesworld.com,psychologytoday.com,smallwarsjournal.com,leicarumors.com,"
                        "abcnews.go.com,sf.funcheap.com,fark.com,nypost.com,archdaily.com,vulture.com",
        "language": "en",
    }
    response = requests.get(os.environ["NEWS_API_URL"], params=params)
    response.raise_for_status()
    articles = response.json().get("articles", [])
    articles_with_images = [article for article in articles if article.get("urlToImage")]
    # sorting articles to get latest news on top
    sorted_articles = sorted(
        articles_with_images,
        key=lambda article: datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00")),
        reverse=True
    )
    return sorted_articles


async def insert_news_in_memory(country=None):
    """Insert news articles into in-memory storage"""
    articles = fetch_news_from_api(country)
    try:
        # Clear old articles
        clear_news_articles()

        added_articles = []
        for article in articles:
            # Create article data
            article_data = {
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "content": "",  # Will be generated later
                "url": article.get("url", ""),
                "link": "",   # Will be generated later
                "urlToImage": article.get("urlToImage", ""),
                "publishedAt": datetime.fromisoformat(article.get("publishedAt").rstrip("Z")).strftime('%d-%m-%Y'),
                "country": country or "",
                "source": article.get("source", {}).get("name", "")
            }

            # Add to in-memory storage
            db_article = add_news_article(article_data)
            added_articles.append(db_article)

        print(f"✓ Inserted {len(added_articles)} articles into memory storage.")
        return added_articles
    except Exception as e:
        print(f"✗ Error filling memory with news: {e}")
        return []


async def generate_content(content):
    payload = {
        "contents": [{
            "parts": [{"text": f"Write a detailed, factual and structured news report based on the following summary: "
                            f"{content} in bullet points. Use specific details and avoid placeholders."}]
        }],
        "generationConfig": {
            "maxOutputTokens": 500
        }
    }
    params = {"key": os.environ["GEMINI_API_KEY"]}
    headers = {"Content-Type": "application/json"}
    response = requests.post(os.environ["GEMINI_API_URL"], json=payload, params=params, headers=headers)
    response.raise_for_status()
    data = response.json()
    return data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "No content generated.")


async def get_donation_link(news):
    payload = {
        "contents": [{
            "parts": [{"text": f"Give me one direct donation link for the following news: {news}."
                            " If no specific link is found, provide a trusted global humanitarian donation link"
                            " for the country mentioned in the news. Only return the URL without any extra text."}]
        }]
    }
    headers = {"Content-Type": "application/json"}
    params = {"key": os.environ["GEMINI_API_KEY"]}
    response = requests.post(os.environ["GEMINI_API_URL"], json=payload, params=params, headers=headers)
    response.raise_for_status()
    data = response.json()
    text_response = (data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "No donation link found"))

    # Extract URL using regex
    url_match = re.search(r"https?://\S+", text_response)
    return url_match.group(0) if url_match else "No valid donation link found"


def get_hero_image(country):
    params = {
        "q": f"humanitarian+crisis+in+{country}",
        "cx": os.environ["SEARCH_ENGINE_ID"],
        "key": os.environ["CUSTOM_SEARCH_API_KEY"],
        "searchType": "image",
        "num": 1
    }
    response = requests.get(os.environ["CUSTOM_SEARCH_URL"], params=params)
    response.raise_for_status()
    data = response.json()
    hero_image_url = data["items"][0]["link"]

    return hero_image_url


def send_newsletter():
    db = next(get_db())  # let's connect with the SQLite database
    article = db.query(NewsArticle).first()  # fetch the latest news article for emailing it
    emails = db.query(AddEmail.email).all()  # get all emails from the AddEmail database
    email_list = [email[0] for email in emails] # convert into a list
    for recipient_email in email_list:
        msg = MIMEMultipart()
        msg['From'] = os.environ["EMAIL"]
        msg['To'] = recipient_email
        msg['Subject'] = f"aidify: Latest News: {article.title}"
        body = f"""<html>
                    <body>
                        <h5><b>{article.title}</b></h5>
                        <img src="{article.urlToImage}" alt="Crisis Image" style="width: 25%; object-fit: cover;"/>
                        <p>{article.description}</p>
                        <p><strong>Published on:</strong> {article.publishedAt}</p>
                    </body>
                </html>"""

        msg.attach(MIMEText(body, 'html'))  # used to convert html body to normal text
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", port=465, context=ssl.create_default_context()) as server:
                server.login(os.environ["EMAIL"], os.environ["PASSWORD"]) # logging in to your email account
                server.sendmail(os.environ["EMAIL"], recipient_email, msg.as_string()) # sending the mail
            print(f"Email sent to {recipient_email}")
        except Exception as e:
            print(f"Error sending email to {recipient_email}: {e}")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    await insert_news_in_memory()
    articles = get_news_articles(limit=30)
    current_yr = datetime.now().strftime("%Y")  # for displaying copyright
    return templates.TemplateResponse("index.html", {
        "request": request,
        "all_articles": articles,
        "year": current_yr
    })


@app.get("/search", response_class=HTMLResponse)
async def search_news(request: Request, country: str = Query(...)):
    await insert_news_in_memory(country)
    articles = get_news_articles(limit=30, country=country)
    if articles:
        hero_image = get_hero_image(country)
        donation_link_hero = await get_donation_link(f"news related to {country}")
        return templates.TemplateResponse("search.html", {
            "request": request,
            "country": country,
            "hero_image": hero_image,
            "donation_link_hero": donation_link_hero,
            "all_articles": articles
        })
    else:
        return RedirectResponse(url=f"/?country_error=true", status_code=303)


@app.get("/news_article/{news_id}/{country}", response_class=HTMLResponse)
async def news_detail(request: Request, news_id: str, country: str):
    articles = get_news_articles()
    article = next((a for a in articles if a['id'] == news_id), None)

    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")

    # Generate content and donation link if not already present
    if not article.get('content'):
        article['content'] = await generate_content(article['title'] + ": " + article['description'])
    if not article.get('link'):
        article['link'] = await get_donation_link(article['title'])

    return templates.TemplateResponse("news_article.html", {"request": request, "article": article, "country": country})


@app.get("/chat", response_class=HTMLResponse)
async def chat(request: Request):
    return templates.TemplateResponse("chat.html", {"request": request})

@app.post("/generate/")
async def generate_chat(data: ChatRequest):
    user_message = data.message
    response = "Hello! The chat feature is yet to be released! But I can help you find crisis news and donation links."
    return {"response": response}


@app.get("/locate", response_class=HTMLResponse)
async def locate(request: Request):
    return templates.TemplateResponse("locate.html", {"request": request})


@app.get("/get_crisis_countries")
async def get_crisis_countries():
    try:
        # Get news articles from memory
        articles = get_news_articles(limit=50)

        # Get country data
        resp = requests.get("https://raw.githubusercontent.com/mledoze/countries/master/countries.json")
        if resp.ok:
            countries = json.loads(resp.text)
        else:
            # Fallback country data
            countries = [
                {"name": {"common": "Ukraine"}, "latlng": [49.0, 32.0]},
                {"name": {"common": "Syria"}, "latlng": [35.0, 38.0]},
                {"name": {"common": "Afghanistan"}, "latlng": [33.0, 65.0]},
                {"name": {"common": "Yemen"}, "latlng": [15.0, 48.0]},
                {"name": {"common": "Somalia"}, "latlng": [10.0, 49.0]}
            ]

        country_data = {country["name"]["common"]: country.get("latlng", [None, None]) for country in countries}

        crisis_countries = []
        for article in articles:
            title = article.get("title", "")
            description = article.get("description", "")

            # Skip articles with certain keywords
            if all(x not in title.lower() for x in ["aid", "for", "to"]):
                for country in list(country_data.keys()):
                    if (country.lower() in title.lower() or
                        country.lower() in description.lower()):
                        lat, lng = country_data[country]
                        if lat and lng:  # Only add if coordinates exist
                            img = article.get("urlToImage", "/static/assets/images/hero-active.jpg")
                            crisis_countries.append({
                                "name": country,
                                "news": title,
                                "img": img,
                                "lat": lat,
                                "lng": lng
                            })
                            country_data.pop(country, None)

        print(f"✓ Found {len(crisis_countries)} crisis locations")
        return {"crisis_countries": crisis_countries}

    except Exception as e:
        print(f"✗ Error getting crisis countries: {e}")
        # Return sample crisis data
        return {
            "crisis_countries": [
                {
                    "name": "Ukraine",
                    "news": "Humanitarian Crisis in Ukraine",
                    "img": "/static/assets/images/hero-active.jpg",
                    "lat": 49.0,
                    "lng": 32.0
                },
                {
                    "name": "Syria",
                    "news": "Emergency Aid Needed in Syria",
                    "img": "/static/assets/images/hero-active.jpg",
                    "lat": 35.0,
                    "lng": 38.0
                }
            ]
        }


@app.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse("about.html", {"request": request})


@app.get("/getmail", response_class=HTMLResponse)
async def get_mail(email: str = Query(...)):
    try:
        # Check if email already exists
        success = add_email(email)
        if not success:
            return RedirectResponse(url="/?error=true", status_code=303)

        print(f"✓ Added {email} to newsletter subscription.")
        return RedirectResponse(url="/?email_success=true", status_code=303)

    except Exception as e:
        print(f"✗ Error adding email: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")


@asynccontextmanager
async def startup_event():
    await get_crisis_countries()
    schedule.every().day.at("08:00").do(send_newsletter)
    # while True:
    #     schedule.run_pending()
    #     time.sleep(60)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))


# Uncomment the lines below to run the app with hot reloading
# if __name__ == "__main__":
#     uvicorn.run("main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), reload=True)

# or write "uvicorn main:app --reload" in terminal
