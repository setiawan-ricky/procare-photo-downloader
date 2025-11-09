"""
Configuration file for ProCare Photo Scraper
This file contains your personal settings and should NOT be committed to git.
"""

# =============================================================================
# AUTHENTICATION
# =============================================================================
# Set to None to use automatic login (recommended)
# The script will prompt for username/password and save the token
BEARER_TOKEN = None

# Or manually set a token if you prefer (not recommended):
# BEARER_TOKEN = "online_auth_xxxxxxxxxxxxx"


# =============================================================================
# DATE RANGE
# =============================================================================
# Specify the date range to download photos (inclusive)
START_YEAR = 2025
START_MONTH = 5  # August

END_YEAR = 2025
END_MONTH = 7  # August


# =============================================================================
# OUTPUT DIRECTORY
# =============================================================================
# Base directory for downloaded photos (school folder will be added automatically)
# 
# With automatic login, photos will be saved as:
#   OUTPUT_DIR/School Name/YYYY-MM/photo.jpg
#
# Example:
#   OUTPUT_DIR = "photos"
#   Result: photos/ABC Preschool/2024-08/photo.jpg
#
# With manual token (no school selection):
#   OUTPUT_DIR/YYYY-MM/photo.jpg
#
OUTPUT_DIR = "photos"


# =============================================================================
# RATE LIMITING
# =============================================================================
# Delays to avoid being rate-limited by ProCare servers
DELAY_BETWEEN_PHOTOS = 0.5  # Seconds between individual photo downloads
DELAY_BETWEEN_PAGES = 1.0   # Seconds between API page requests


# =============================================================================
# ADVANCED OPTIONS
# =============================================================================
# Override the requested-from IP if needed (usually not necessary)
# Leave as None to use the default
REQUESTED_FROM_IP = None
