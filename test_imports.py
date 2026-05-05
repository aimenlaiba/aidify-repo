#!/usr/bin/env python3

print("Testing Python imports...")

try:
    import os
    print("✓ os imported successfully")
except ImportError as e:
    print(f"✗ Failed to import os: {e}")

try:
    import requests
    print("✓ requests imported successfully")
except ImportError as e:
    print(f"✗ Failed to import requests: {e}")

try:
    import fastapi
    print("✓ fastapi imported successfully")
except ImportError as e:
    print(f"✗ Failed to import fastapi: {e}")

try:
    import uvicorn
    print("✓ uvicorn imported successfully")
except ImportError as e:
    print(f"✗ Failed to import uvicorn: {e}")

try:
    import pandas as pd
    print("✓ pandas imported successfully")
except ImportError as e:
    print(f"✗ Failed to import pandas: {e}")

try:
    from sqlalchemy import create_engine
    print("✓ sqlalchemy imported successfully")
except ImportError as e:
    print(f"✗ Failed to import sqlalchemy: {e}")

try:
    from pydantic import BaseModel
    print("✓ pydantic imported successfully")
except ImportError as e:
    print(f"✗ Failed to import pydantic: {e}")

try:
    from dotenv import load_dotenv
    print("✓ python-dotenv imported successfully")
except ImportError as e:
    print(f"✗ Failed to import python-dotenv: {e}")

try:
    import schedule
    print("✓ schedule imported successfully")
except ImportError as e:
    print(f"✗ Failed to import schedule: {e}")

try:
    import jinja2
    print("✓ jinja2 imported successfully")
except ImportError as e:
    print(f"✗ Failed to import jinja2: {e}")

print("\nAll core imports tested!")
print("Python version:", end=" ")
import sys
print(sys.version)
