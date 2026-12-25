import os
import zipfile
import requests
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
os.makedirs(DATA_DIR, exist_ok=True)

KAGGLE_USERNAME = os.getenv('KAGGLE_USERNAME', '').strip()
KAGGLE_KEY = os.getenv('KAGGLE_KEY', '').strip()
if not KAGGLE_USERNAME or not KAGGLE_KEY:
    raise RuntimeError("Missing KAGGLE_USERNAME or KAGGLE_KEY. Set them in your local .env file.")

DATASET_SLUG = "olistbr/brazilian-ecommerce"
DOWNLOAD_URL = f"https://www.kaggle.com/api/v1/datasets/download/{DATASET_SLUG}"
ZIP_PATH = os.path.join(DATA_DIR, "brazilian-ecommerce.zip")

print(f"1. Requesting download URL from Kaggle API for '{DATASET_SLUG}'...")
r_init = requests.get(DOWNLOAD_URL, auth=(KAGGLE_USERNAME, KAGGLE_KEY), allow_redirects=False)

if r_init.status_code in (301, 302, 303, 307):
    storage_url = r_init.headers['Location']
    print(f"Redirect received to signed storage URL.")
else:
    r_init.raise_for_status()
    storage_url = DOWNLOAD_URL

print("2. Downloading archive from storage (without Basic Auth header)...")
# Important: Do not send auth headers to Google Cloud Storage signed URLs
with requests.get(storage_url, stream=True) as r_stream:
    r_stream.raise_for_status()
    total_len = int(r_stream.headers.get('content-length', 0))
    print(f"Total size: {total_len / (1024*1024):.2f} MB")
    downloaded = 0
    with open(ZIP_PATH, 'wb') as f:
        for chunk in r_stream.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                print(f"Downloaded: {downloaded / (1024*1024):.1f} MB", end='\r')

print(f"\nDownload completed: {os.path.getsize(ZIP_PATH) / (1024*1024):.2f} MB.")

print("3. Extracting 9 CSV files...")
with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
    zip_ref.extractall(DATA_DIR)

extracted_files = [f for f in sorted(os.listdir(DATA_DIR)) if f.endswith('.csv')]
print(f"Extracted {len(extracted_files)} CSV files successfully:")
for f in extracted_files:
    size_mb = os.path.getsize(os.path.join(DATA_DIR, f)) / (1024 * 1024)
    print(f"  - {f}: {size_mb:.2f} MB")

print("All CSVs ready in /data!")
