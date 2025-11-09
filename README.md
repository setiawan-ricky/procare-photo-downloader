# ProCare Photo Scraper

A Python script to download photos from ProCare Connect for parents who want to backup their children's photos locally.

## Features

- 📅 Download photos by date range (e.g., August 2024 - August 2025)
- 🏫 **Automatic school detection and selection** - handles multiple schools
- 📁 Automatic organization by school and month
- 🔄 Pagination support (handles any number of photos)
- ⏱️ Rate limiting to avoid being blocked
- 🔒 Secure configuration (keeps your auth token private)
- ✅ **Smart duplicate detection** - safely resume interrupted downloads
- 🔄 **Re-run safe** - existing photos are automatically skipped, no re-downloads

## Setup

### 1. Install Python Dependencies

First, create a virtual environment and install required packages:

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows

# Install dependencies
pip install requests
```

### 2. Configure Your Settings

Edit `config.py` with your desired date range:

```python
BEARER_TOKEN = None  # Use automatic login (recommended)
START_YEAR = 2024
START_MONTH = 8
END_YEAR = 2025
END_MONTH = 8
OUTPUT_DIR = "photos"
```

**That's it!** The script will automatically prompt you for your ProCare username and password when you run it.

### 3. Authentication

The script uses **automatic authentication** with school selection - just run it and enter your credentials when prompted:

```
ProCare Connect Login
==================================================
Email: your.email@example.com
Password: ********
✓ Successfully logged in as: your.email@example.com
✓ Token saved to .auth_token

Fetching schools...
✓ Using school: My Child's School
```

**If you have multiple schools:**
```
Fetching schools...

Found 2 schools associated with your account:
==================================================
1. ABC Preschool (ID: 12345)
2. XYZ Daycare (ID: 67890)

Select school (1-2): 1

✓ Selected: ABC Preschool
  Changing to this school...
✓ Successfully switched to ABC Preschool
```

**Benefits:**
- ✅ No need to find tokens in browser developer tools
- ✅ Automatic school detection and selection
- ✅ Easy school switching (prompted each run if multiple schools)
- ✅ Automatic token validation and refresh
- ✅ Photos organized by school name
- ✅ Prompts for new login only when token expires

<details>
<summary><b>Alternative: Manual Token (Advanced)</b></summary>

If you prefer to manually set a token, you can find it using your browser's Developer Tools:

#### Chrome/Edge Instructions:

1. **Open ProCare Connect** in your browser and log in:
   - Go to https://schools.procareconnect.com/
   - Log in with your account

2. **Open Developer Tools**:
   - Press `F12` or `Cmd+Option+I` (Mac) or `Ctrl+Shift+I` (Windows/Linux)
   - Click on the **Network** tab

3. **Navigate to Photos**:
   - In ProCare Connect, click on the Photos section
   - The Network tab will show several requests

4. **Find the API Request**:
   - Look for a request to `api-school.procareconnect.com`
   - It will look something like: `photos/?page=1&filters...`
   - Click on this request

5. **Copy the Bearer Token**:
   - In the request details, click on the **Headers** tab
   - Scroll down to **Request Headers**
   - Find the `authorization` header
   - It will look like: `Authorization: Bearer online_auth_xxxxxxxxxxxxx`
   - Copy everything after "Bearer " (e.g., `online_auth_xxxxxxxxxxxxx`)

6. **Paste into config.py**:
   ```python
   BEARER_TOKEN = "online_auth_xxxxxxxxxxxxx"
   ```

</details>



## Usage

### Basic Usage

Run the script:

```bash
# Make sure virtual environment is activated
source venv/bin/activate  # If not already activated

# Run the scraper
python3 procare_photo_scraper.py
```

**Note:** The script automatically skips already downloaded photos. You can safely:
- Stop and restart the script anytime
- Re-run it to get new photos from the same date range
- Change the date range in config.py to download additional months

### Running in Background

For large date ranges, you may want to run it in the background:

```bash
# Run in background with logs
nohup python3 procare_photo_scraper.py > scraper.log 2>&1 &

# Monitor progress
tail -f scraper.log

# Check status
ps aux | grep procare_photo_scraper
```

## Configuration Options

Edit `config.py` to customize:

| Option | Description | Default |
|--------|-------------|---------|
| `BEARER_TOKEN` | Your auth token (required) | None |
| `START_YEAR` / `START_MONTH` | Start of date range | 2024, 8 |
| `END_YEAR` / `END_MONTH` | End of date range | 2025, 8 |
| `OUTPUT_DIR` | Where to save photos | "photos" |
| `DELAY_BETWEEN_PHOTOS` | Seconds between downloads | 0.5 |
| `DELAY_BETWEEN_PAGES` | Seconds between API pages | 1.0 |
| `REQUESTED_FROM_IP` | Optional IP override | None |

## Output Structure

Photos are organized by school (if applicable) and then by month:

### Single School or Manual Token:
```
photos/
├── 2024-08/
│   ├── 2024-08_photo-id-1_timestamp.jpg
│   ├── 2024-08_photo-id-2_timestamp.jpg
│   └── ...
├── 2024-09/
│   └── ...
└── 2025-08/
    └── ...
```

### Multiple Schools (Automatic Auth):
```
photos/
├── ABC Preschool/
│   ├── 2024-08/
│   │   ├── 2024-08_photo-id-1_timestamp.jpg
│   │   └── ...
│   ├── 2024-09/
│   │   └── ...
│   └── 2025-08/
│       └── ...
└── XYZ Daycare/
    ├── 2024-08/
    │   └── ...
    └── 2025-08/
        └── ...
```

**Note:** School names are automatically sanitized for filesystem compatibility (special characters replaced with underscores).

## Resume & Re-run Examples

### Example 1: Interrupted Download

If you stop the script while it's downloading October 2024:

```
Processing 2024-10...
  Fetching page 5...
    Downloading 2024-10_abc123.jpg...
    ^C (Ctrl+C pressed - script stopped)
```

When you re-run it:

```
Processing 2024-10...
  Fetching page 1...
    Skipping 2024-10_xyz789.jpg (already exists)
    Skipping 2024-10_abc456.jpg (already exists)
    ... (skips all previously downloaded)
    Downloading 2024-10_new123.jpg...  ← Continues from where it left off
Downloaded 50 new photos for 2024-10 (skipped 200 existing)
```

### Example 2: Running Again Later

Run the script in January 2025 for Aug 2024-Aug 2025:
```
Downloaded 3854 new photos
```

Run it again in February 2025 with the same date range:
```
Downloaded 150 new photos (skipped 3854 existing)  ← Only new photos from Feb
```

### Example 3: Expanding Date Range

Original config:
```python
START_YEAR = 2024
START_MONTH = 8
END_YEAR = 2025
END_MONTH = 8
```

Later, update to include September 2025:
```python
END_YEAR = 2025
END_MONTH = 9  # Extended range
```

Re-run the script - it will skip all existing photos and only download September 2025.

## Troubleshooting

### "ERROR: config.py not found!"

The `config.py` file should be in the same directory as the script. If it's missing, create it with the date range you want to download.

### Authentication Issues

If you have trouble logging in:
1. **Check your credentials** - Make sure email and password are correct
2. **Check your internet connection** - The script needs to connect to ProCare servers
3. **Delete old token** - Remove `.auth_token` file and try again: `rm .auth_token`
4. **Manual token** - Use the manual token method in the README if automatic login fails

### "401 Unauthorized" or API errors

Your token may have expired. The script will automatically detect this and prompt you to log in again. 

If you continue to get 401 errors:
1. Delete the token file: `rm .auth_token`
2. Run the script again - it will prompt for fresh credentials

### Photos downloading very slowly

This is normal! The script includes rate limiting to avoid being blocked:
- 0.5s between each photo
- 1s between each page of results

You can adjust these in `config.py` but be careful not to set them too low.

### Script stopped/crashed

**Don't worry!** The script has built-in resume capability. Just run it again:
```bash
python3 procare_photo_scraper.py
```

**How it works:**
- Before downloading each photo, the script checks if it already exists
- Existing photos are automatically skipped (no re-download)
- Only new/missing photos will be downloaded
- You'll see output like: `Downloaded 0 new photos for 2024-08 (skipped 142 existing)`

This means you can:
- ✅ Stop the script at any time (Ctrl+C)
- ✅ Resume later without losing progress
- ✅ Re-run the script multiple times safely
- ✅ Update your date range to include new months

## Security Notes

- ⚠️ **Never commit `config.py` or `.auth_token`** to version control
- The `.gitignore` file is already set up to exclude these sensitive files
- Your credentials and token provide access to your ProCare account - keep them private
- The `.auth_token` file is created with restricted permissions (readable only by you)
- Tokens expire periodically for security - the script will automatically prompt for re-authentication

## License

Free to use for personal photo backup purposes.

## Disclaimer

This tool is for personal use to backup your own family photos from ProCare Connect. Please use responsibly and respect ProCare's terms of service.
