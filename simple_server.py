#!/usr/bin/env python3
"""
Ultra-simple Aidify MVP that works with minimal dependencies
"""

import sys
import os
from datetime import datetime

print("🌍 AIDIFY MVP - Starting...")

# Check Python version
print(f"Python version: {sys.version}")

# Try to import required modules
try:
    import json
    print("✓ json")
except ImportError:
    print("❌ json not available")
    sys.exit(1)

try:
    from http.server import HTTPServer, SimpleHTTPRequestHandler
    from urllib.parse import urlparse, parse_qs
    print("✓ http.server")
except ImportError:
    print("❌ http.server not available")
    sys.exit(1)

# Sample news data
SAMPLE_NEWS = [
    {
        "id": "1",
        "title": "Humanitarian Crisis in Ukraine",
        "description": "Ongoing humanitarian situation requires international aid",
        "url": "https://example.com/ukraine",
        "urlToImage": "https://via.placeholder.com/400x200?text=Ukraine+Crisis",
        "publishedAt": "18-01-2025",
        "country": "Ukraine"
    },
    {
        "id": "2", 
        "title": "Emergency Aid Needed in Syria",
        "description": "Critical humanitarian assistance required for displaced families",
        "url": "https://example.com/syria",
        "urlToImage": "https://via.placeholder.com/400x200?text=Syria+Aid",
        "publishedAt": "18-01-2025",
        "country": "Syria"
    },
    {
        "id": "3",
        "title": "Natural Disaster Response in Philippines",
        "description": "Emergency response teams deployed after recent typhoon",
        "url": "https://example.com/philippines", 
        "urlToImage": "https://via.placeholder.com/400x200?text=Philippines+Disaster",
        "publishedAt": "18-01-2025",
        "country": "Philippines"
    }
]

CRISIS_LOCATIONS = [
    {
        "name": "Ukraine",
        "news": "Humanitarian Crisis in Ukraine", 
        "img": "https://via.placeholder.com/400x200?text=Ukraine+Crisis",
        "lat": 49.0,
        "lng": 32.0
    },
    {
        "name": "Syria",
        "news": "Emergency Aid Needed in Syria",
        "img": "https://via.placeholder.com/400x200?text=Syria+Aid", 
        "lat": 35.0,
        "lng": 38.0
    }
]

class AidifyHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query = parse_qs(parsed_path.query)
        
        if path == '/':
            self.serve_home()
        elif path == '/health':
            self.serve_health()
        elif path == '/get_crisis_countries':
            self.serve_crisis_countries()
        elif path == '/search':
            country = query.get('country', [''])[0]
            self.serve_search(country)
        elif path.startswith('/static/'):
            # Serve static files
            super().do_GET()
        else:
            self.serve_404()
    
    def serve_home(self):
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Aidify MVP</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
            <style>
                .crisis-card {{ margin-bottom: 20px; }}
                .crisis-img {{ height: 200px; object-fit: cover; }}
            </style>
        </head>
        <body>
            <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
                <div class="container">
                    <a class="navbar-brand" href="/">🌍 Aidify MVP</a>
                    <div class="navbar-nav">
                        <a class="nav-link" href="/">Home</a>
                        <a class="nav-link" href="#map">Map</a>
                        <a class="nav-link" href="/health">Health</a>
                    </div>
                </div>
            </nav>
            
            <div class="container mt-4">
                <h1>Crisis News & Humanitarian Aid</h1>
                <p class="lead">Latest crisis news and donation opportunities</p>
                
                <div class="row">
                    <div class="col-md-8">
                        <h3>Latest News</h3>
                        <div class="row">
        """
        
        for article in SAMPLE_NEWS:
            html += f"""
                            <div class="col-md-6 crisis-card">
                                <div class="card">
                                    <img src="{article['urlToImage']}" class="card-img-top crisis-img" alt="Crisis Image">
                                    <div class="card-body">
                                        <h5 class="card-title">{article['title']}</h5>
                                        <p class="card-text">{article['description']}</p>
                                        <small class="text-muted">{article['publishedAt']}</small><br>
                                        <a href="{article['url']}" class="btn btn-primary btn-sm mt-2">Read More</a>
                                        <a href="https://www.redcross.org/donate" class="btn btn-success btn-sm mt-2">Donate</a>
                                    </div>
                                </div>
                            </div>
            """
        
        html += f"""
                        </div>
                    </div>
                    <div class="col-md-4">
                        <h3>Crisis Map</h3>
                        <div id="map" style="height: 400px; width: 100%;"></div>
                    </div>
                </div>
            </div>
            
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <script>
                // Initialize map
                var map = L.map('map').setView([20, 0], 2);
                L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png').addTo(map);
                
                // Add crisis markers
                fetch('/get_crisis_countries')
                    .then(response => response.json())
                    .then(data => {{
                        data.crisis_countries.forEach(function(location) {{
                            if (location.lat && location.lng) {{
                                var marker = L.marker([location.lat, location.lng]).addTo(map);
                                marker.bindPopup(`
                                    <div>
                                        <h6>${{location.name}}</h6>
                                        <p>${{location.news}}</p>
                                        <a href="https://www.redcross.org/donate" target="_blank" class="btn btn-sm btn-primary">Donate</a>
                                    </div>
                                `);
                            }}
                        }});
                    }})
                    .catch(error => console.error('Error loading crisis locations:', error));
            </script>
        </body>
        </html>
        """
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def serve_health(self):
        health_data = {
            "status": "healthy",
            "message": "Aidify MVP is running",
            "articles_count": len(SAMPLE_NEWS),
            "crisis_locations": len(CRISIS_LOCATIONS),
            "python_version": sys.version
        }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(health_data, indent=2).encode())
    
    def serve_crisis_countries(self):
        response_data = {"crisis_countries": CRISIS_LOCATIONS}
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response_data).encode())
    
    def serve_search(self, country):
        filtered_news = [article for article in SAMPLE_NEWS 
                        if country.lower() in article['title'].lower() or 
                           country.lower() in article['description'].lower()]
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Search Results - {country}</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        </head>
        <body>
            <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
                <div class="container">
                    <a class="navbar-brand" href="/">🌍 Aidify MVP</a>
                </div>
            </nav>
            
            <div class="container mt-4">
                <h1>News for {country}</h1>
                <p>Found {len(filtered_news)} articles</p>
                <a href="/" class="btn btn-secondary mb-3">← Back to Home</a>
                
                <div class="row">
        """
        
        for article in filtered_news:
            html += f"""
                    <div class="col-md-6 mb-3">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="card-title">{article['title']}</h5>
                                <p class="card-text">{article['description']}</p>
                                <a href="{article['url']}" class="btn btn-primary">Read More</a>
                                <a href="https://www.redcross.org/donate" class="btn btn-success">Donate</a>
                            </div>
                        </div>
                    </div>
            """
        
        html += """
                </div>
            </div>
        </body>
        </html>
        """
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def serve_404(self):
        html = """
        <!DOCTYPE html>
        <html>
        <head><title>404 - Not Found</title></head>
        <body>
            <h1>404 - Page Not Found</h1>
            <p><a href="/">Go back to home</a></p>
        </body>
        </html>
        """
        
        self.send_response(404)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())

if __name__ == "__main__":
    PORT = 8000
    
    print(f"🚀 Starting Aidify MVP server on port {PORT}")
    print(f"📍 Open: http://localhost:{PORT}")
    print(f"🔍 Health: http://localhost:{PORT}/health")
    print(f"🗺️ Map: http://localhost:{PORT}#map")
    print("\nPress Ctrl+C to stop the server")
    
    try:
        server = HTTPServer(('localhost', PORT), AidifyHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
        server.server_close()
