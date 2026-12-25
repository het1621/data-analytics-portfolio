"""
Script: download_data.py
Purpose: Download the 'Cookie Cats' A/B testing dataset from Kaggle into /data and extract.
"""

import os
import zipfile
import requests
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_DIR = os.path.dirname(BASE_DIR)
DATA_DIR = os.path.join(BASE_DIR, 'data')
os.makedirs(DATA_DIR, exist_ok=True)

# Load environment credentials
ENV_PATH = os.path.join(ROOT_DIR, '.env')
load_dotenv(ENV_PATH)

KAGGLE_USERNAME = os.getenv('KAGGLE_USERNAME', '').strip()
KAGGLE_KEY = os.getenv('KAGGLE_KEY', '').strip()
if not KAGGLE_USERNAME or not KAGGLE_KEY:
    raise RuntimeError("Missing KAGGLE_USERNAME or KAGGLE_KEY. Set them in your local .env file.")

DATASET_SLUG = "yufengsui/mobile-games-ab-testing"
ZIP_PATH = os.path.join(DATA_DIR, 'cookie_cats.zip')

print(f"1. Requesting download URL from Kaggle for '{DATASET_SLUG}'...")
r_init = requests.get(
    f"https://www.kaggle.com/api/v1/datasets/download/{DATASET_SLUG}",
    auth=(KAGGLE_USERNAME, KAGGLE_KEY),
    allow_redirects=False
)

if r_init.status_code in (301, 302, 303, 307):
    download_url = r_init.headers['Location']
    print(f"Redirect received to signed storage URL.")
else:
    r_init.raise_for_status()
    download_url = f"https://www.kaggle.com/api/v1/datasets/download/{DATASET_SLUG}"

print("2. Downloading dataset archive (without Auth headers)...")
with requests.get(download_url, stream=True) as r_stream:
    r_stream.raise_for_status()
    with open(ZIP_PATH, 'wb') as f:
        for chunk in r_stream.iter_content(chunk_size=64 * 1024):
            if chunk:
                f.write(chunk)

print(f"Downloaded archive successfully: {os.path.getsize(ZIP_PATH):,} bytes.")

print("3. Extracting CSV files...")
with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
    zip_ref.extractall(DATA_DIR)

extracted_files = [f for f in os.listdir(DATA_DIR) if f.endswith('.csv')]
print(f"Extracted CSV files:")
for f in extracted_files:
    print(f" - {f} ({os.path.getsize(os.path.join(DATA_DIR, f)):,} bytes)")

print("Cookie Cats dataset is ready in /data!")

