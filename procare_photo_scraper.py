#!/usr/bin/env python3
"""
ProCare Connect Photo Scraper
Downloads photos from ProCare Connect API for a specified date range.
"""

import requests
import time
import os
import sys
from datetime import datetime, timedelta
from urllib.parse import urlparse
import json

try:
    import config
except ImportError:
    print("ERROR: config.py not found!")
    print("Please copy config.example.py to config.py and fill in your details.")
    sys.exit(1)

try:
    from auth import get_authenticated_token
except ImportError:
    print("ERROR: auth.py not found!")
    print("Please ensure auth.py is in the same directory as this script.")
    sys.exit(1)


class ProCarePhotoScraper:
    def __init__(self, bearer_token, output_dir="photos", school_name=None,
                 delay_between_photos=0.5, delay_between_pages=1.0, requested_from_ip=None):
        self.base_url = "https://api-school.procareconnect.com/api/web/parent/photos/"
        self.bearer_token = bearer_token
        self.base_output_dir = output_dir
        self.school_name = school_name
        self.delay_between_photos = delay_between_photos
        self.delay_between_pages = delay_between_pages
        
        # If school name provided, add it to the path
        if school_name:
            # Sanitize school name for filesystem
            safe_school_name = self.sanitize_filename(school_name)
            self.output_dir = os.path.join(output_dir, safe_school_name)
        else:
            self.output_dir = output_dir
        
        # Use provided IP or a default placeholder
        requested_from = requested_from_ip or '0.0.0.0'
        
        self.headers = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-US,en;q=0.9',
            'authorization': f'Bearer {bearer_token}',
            'origin': 'https://schools.procareconnect.com',
            'priority': 'u=1, i',
            'referer': 'https://schools.procareconnect.com/',
            'requested-from': requested_from,
            'sec-ch-ua': '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-site',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
        }
        
        os.makedirs(self.output_dir, exist_ok=True)
    
    @staticmethod
    def sanitize_filename(name):
        """Sanitize a string for use as a filename or directory name."""
        # Replace problematic characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '_')
        # Remove leading/trailing spaces and dots
        name = name.strip('. ')
        return name
    
    def get_month_range(self, year, month):
        """Get the start and end datetime strings for a given month."""
        start_date = datetime(year, month, 1)
        
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)
        
        datetime_from = start_date.strftime("%Y-%m-%d %H:%M")
        datetime_to = end_date.strftime("%Y-%m-%d %H:%M")
        
        return datetime_from, datetime_to
    
    def fetch_photos_page(self, page, datetime_from, datetime_to):
        """Fetch a single page of photos for a given date range."""
        params = {
            'page': page,
            'filters[photo][datetime_from]': datetime_from,
            'filters[photo][datetime_to]': datetime_to
        }
        
        try:
            response = requests.get(self.base_url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching page {page}: {e}")
            return None
    
    def download_photo(self, photo_url, filename):
        """Download a single photo."""
        try:
            response = requests.get(photo_url, headers=self.headers, stream=True)
            response.raise_for_status()
            
            filepath = os.path.join(self.output_dir, filename)
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            return True
        except requests.exceptions.RequestException as e:
            print(f"Error downloading {filename}: {e}")
            return False
    
    def scrape_month(self, year, month):
        """Scrape all photos for a given month."""
        datetime_from, datetime_to = self.get_month_range(year, month)
        month_str = f"{year}-{month:02d}"
        
        print(f"\nProcessing {month_str}...")
        print(f"Date range: {datetime_from} to {datetime_to}")
        
        month_dir = os.path.join(self.output_dir, month_str)
        os.makedirs(month_dir, exist_ok=True)
        
        page = 1
        total_downloaded = 0
        total_skipped = 0
        
        while True:
            print(f"  Fetching page {page}...")
            data = self.fetch_photos_page(page, datetime_from, datetime_to)
            
            if not data:
                print(f"  Failed to fetch page {page}")
                break
            
            photos = data.get('photos', [])
            
            if not photos:
                print(f"  No more photos on page {page}")
                break
            
            print(f"  Found {len(photos)} photos on page {page}")
            
            total_photos = data.get('total', 0)
            per_page = data.get('per_page', 30)
            total_pages = (total_photos + per_page - 1) // per_page
            
            print(f"  Progress: page {page}/{total_pages} (total photos: {total_photos})")
            
            for photo in photos:
                photo_id = photo.get('id', 'unknown')
                photo_url = photo.get('main_url') or photo.get('file_path') or photo.get('url')
                
                if not photo_url:
                    print(f"    Skipping photo {photo_id}: no URL found")
                    continue
                
                ext = os.path.splitext(urlparse(photo_url).path)[1] or '.jpg'
                created_at = photo.get('created_at', '').replace(':', '-').replace(' ', '_')
                filename = f"{month_str}_{photo_id}_{created_at}{ext}"
                filename = os.path.join(month_str, filename)
                
                filepath = os.path.join(self.output_dir, filename)
                if os.path.exists(filepath):
                    total_skipped += 1
                    if total_skipped <= 3 or total_skipped % 10 == 0:
                        print(f"    Skipping {filename} (already exists)")
                    continue
                
                print(f"    Downloading {filename}...")
                if self.download_photo(photo_url, filename):
                    total_downloaded += 1
                
                time.sleep(self.delay_between_photos)
            
            if page >= total_pages or page >= 1000:
                break
            
            page += 1
            time.sleep(self.delay_between_pages)
        
        if total_skipped > 0:
            print(f"Downloaded {total_downloaded} new photos for {month_str} (skipped {total_skipped} existing)")
        else:
            print(f"Downloaded {total_downloaded} new photos for {month_str}")
        return total_downloaded
    
    def scrape_date_range(self, start_year, start_month, end_year, end_month):
        """Scrape photos for a date range (inclusive)."""
        print(f"Starting photo scraper from {start_year}-{start_month:02d} to {end_year}-{end_month:02d}")
        print(f"NOTE: Already downloaded photos will be automatically skipped.")
        print()
        
        current_date = datetime(start_year, start_month, 1)
        end_date = datetime(end_year, end_month, 1)
        
        total_new_photos = 0
        
        while current_date <= end_date:
            count = self.scrape_month(current_date.year, current_date.month)
            total_new_photos += count
            
            if current_date.month == 12:
                current_date = datetime(current_date.year + 1, 1, 1)
            else:
                current_date = datetime(current_date.year, current_date.month + 1, 1)
        
        print(f"\n{'='*60}")
        print(f"Scraping complete! Downloaded {total_new_photos} new photos")
        print(f"Photos saved to: {os.path.abspath(self.output_dir)}")


def main():
    print(f"ProCare Photo Scraper")
    print(f"Date range: {config.START_YEAR}-{config.START_MONTH:02d} to {config.END_YEAR}-{config.END_MONTH:02d}")
    print(f"Output directory: {config.OUTPUT_DIR}")
    print()
    
    # Get authentication token and school info
    bearer_token = None
    school_info = None
    
    # First check if token is provided in config (legacy support)
    if hasattr(config, 'BEARER_TOKEN') and config.BEARER_TOKEN and config.BEARER_TOKEN != "your_bearer_token_here":
        bearer_token = config.BEARER_TOKEN
        print("Using token from config.py")
        print("Note: Manual tokens don't support automatic school selection.")
        print("      Schools must be selected via ProCare website before running.")
    else:
        # Use automatic authentication
        bearer_token, school_info = get_authenticated_token()
        if not bearer_token:
            print("\n✗ Authentication failed. Cannot proceed without valid token.")
            sys.exit(1)
    
    print()
    
    # Extract school name if available
    school_name = school_info.get('name') if school_info else None
    
    scraper = ProCarePhotoScraper(
        bearer_token=bearer_token,
        output_dir=config.OUTPUT_DIR,
        school_name=school_name,
        delay_between_photos=config.DELAY_BETWEEN_PHOTOS,
        delay_between_pages=config.DELAY_BETWEEN_PAGES,
        requested_from_ip=config.REQUESTED_FROM_IP
    )
    
    if school_name:
        print(f"Photos will be saved to: {scraper.output_dir}")
        print()
    
    scraper.scrape_date_range(
        start_year=config.START_YEAR,
        start_month=config.START_MONTH,
        end_year=config.END_YEAR,
        end_month=config.END_MONTH
    )


if __name__ == "__main__":
    main()
