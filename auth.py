"""
Authentication module for ProCare Connect
Handles login, token validation, and token storage
"""

import requests
import json
import os
import getpass
from pathlib import Path


class ProCareAuth:
    def __init__(self, token_file=".auth_token"):
        self.token_file = token_file
        self.auth_url = "https://online-auth.procareconnect.com/sessions/"
        self.test_url = "https://api-school.procareconnect.com/api/web/parent/photos/"
        self.schools_url = "https://api-school.procareconnect.com/api/web/user/schools/"
        self.school_change_url = "https://api-school.procareconnect.com/api/web/school/change/"
        self.token = None
        self.selected_school = None
        
        self.headers = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-US,en;q=0.9',
            'content-type': 'application/json',
            'origin': 'https://schools.procareconnect.com',
            'priority': 'u=1, i',
            'referer': 'https://schools.procareconnect.com/',
            'requested-from': '0.0.0.0',
            'sec-ch-ua': '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-site',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
        }
    
    def load_token_from_file(self):
        """Load token from file if it exists."""
        if os.path.exists(self.token_file):
            try:
                with open(self.token_file, 'r') as f:
                    data = json.load(f)
                    self.token = data.get('auth_token')
                    self.selected_school = data.get('selected_school')
                    return self.token
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not read token file: {e}")
                return None
        return None
    
    def save_token_to_file(self, auth_response, school_info=None):
        """Save token and user info to file."""
        try:
            data_to_save = auth_response.copy() if isinstance(auth_response, dict) else auth_response
            if school_info:
                data_to_save['selected_school'] = school_info
            
            with open(self.token_file, 'w') as f:
                json.dump(data_to_save, f, indent=2)
            # Make file readable only by owner for security
            os.chmod(self.token_file, 0o600)
            print(f"✓ Token saved to {self.token_file}")
        except IOError as e:
            print(f"Warning: Could not save token to file: {e}")
    
    def validate_token(self, token):
        """Test if token is valid by making a simple API request."""
        if not token:
            return False
        
        try:
            headers = self.headers.copy()
            headers['authorization'] = f'Bearer {token}'
            
            # Try to fetch first page with minimal results
            params = {
                'page': 1,
                'filters[photo][datetime_from]': '2020-01-01 00:00',
                'filters[photo][datetime_to]': '2020-01-31 23:59'
            }
            
            response = requests.get(self.test_url, headers=headers, params=params, timeout=10)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False
    
    def login(self, email, password):
        """Login with email and password to get auth token."""
        payload = {
            "email": email,
            "password": password,
            "role": "carer",
            "platform": "web"
        }
        
        try:
            response = requests.post(self.auth_url, headers=self.headers, json=payload, timeout=10)
            response.raise_for_status()
            
            auth_data = response.json()
            self.token = auth_data.get('auth_token')
            
            if self.token:
                self.save_token_to_file(auth_data)
                user_email = auth_data.get('user', {}).get('email', 'unknown')
                print(f"✓ Successfully logged in as: {user_email}")
                return self.token
            else:
                print("Error: No auth token in response")
                return None
                
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                print("✗ Login failed: Invalid email or password")
            else:
                print(f"✗ Login failed: {e}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"✗ Network error during login: {e}")
            return None
        except json.JSONDecodeError:
            print("✗ Invalid response from server")
            return None
    
    def get_schools(self, token):
        """Fetch list of schools associated with the account."""
        if not token:
            return None
        
        try:
            headers = self.headers.copy()
            headers['authorization'] = f'Bearer {token}'
            
            response = requests.get(self.schools_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            schools_data = response.json()
            
            # API returns 'carer_schools' and 'teacher_schools'
            # We want the carer schools for parents
            schools = schools_data.get('carer_schools', [])
            
            # Fallback to 'schools' key if it exists (in case API changes)
            if not schools:
                schools = schools_data.get('schools', [])
            
            return schools
        except requests.exceptions.RequestException as e:
            print(f"Error fetching schools: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response status: {e.response.status_code}")
                print(f"Response body: {e.response.text[:500]}")
            return None
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON response when fetching schools: {e}")
            return None
    
    def change_school(self, token, school_id):
        """Change the active school."""
        if not token or not school_id:
            return False
        
        try:
            headers = self.headers.copy()
            headers['authorization'] = f'Bearer {token}'
            
            payload = {
                "auth_for": "carer",
                "school_id": school_id
            }
            
            response = requests.post(self.school_change_url, headers=headers, json=payload, timeout=10)
            response.raise_for_status()
            
            return True
        except requests.exceptions.RequestException as e:
            print(f"Error changing school: {e}")
            return False
    
    def select_school(self, token):
        """
        Fetch schools and prompt user to select one if multiple exist.
        Returns school info dict or None.
        """
        print("\nFetching schools...")
        schools = self.get_schools(token)
        
        if not schools:
            print("✗ Could not fetch schools list")
            return None
        
        if len(schools) == 1:
            school = schools[0]
            school_name = school.get('name', 'Unknown School')
            school_id = school.get('id')
            print(f"✓ Only one school found: {school_name}")
            self.selected_school = {
                'id': school_id,
                'name': school_name
            }
            return self.selected_school
        
        # Multiple schools - let user choose
        print(f"\nFound {len(schools)} schools associated with your account:")
        print("=" * 50)
        for idx, school in enumerate(schools, 1):
            school_name = school.get('name', 'Unknown')
            school_id = school.get('id', 'N/A')
            print(f"{idx}. {school_name} (ID: {school_id})")
        print()
        
        while True:
            try:
                choice = input(f"Select school (1-{len(schools)}): ").strip()
                choice_idx = int(choice) - 1
                
                if 0 <= choice_idx < len(schools):
                    selected = schools[choice_idx]
                    school_id = selected.get('id')
                    school_name = selected.get('name', 'Unknown School')
                    
                    print(f"\n✓ Selected: {school_name}")
                    print(f"  Changing to this school...")
                    
                    if self.change_school(token, school_id):
                        print(f"✓ Successfully switched to {school_name}")
                        self.selected_school = {
                            'id': school_id,
                            'name': school_name
                        }
                        return self.selected_school
                    else:
                        print(f"✗ Failed to switch to {school_name}")
                        return None
                else:
                    print(f"Please enter a number between 1 and {len(schools)}")
            except ValueError:
                print("Please enter a valid number")
            except KeyboardInterrupt:
                print("\n\nSchool selection cancelled")
                return None
    
    def prompt_for_credentials(self):
        """Prompt user for email and password."""
        print("\nProCare Connect Login")
        print("=" * 50)
        email = input("Email: ").strip()
        password = getpass.getpass("Password: ")
        return email, password
    
    def get_valid_token(self, force_login=False):
        """
        Get a valid token, either from file or by logging in.
        
        Args:
            force_login: If True, skip token validation and force new login
            
        Returns:
            Tuple of (token, school_info) or (None, None) if login fails
        """
        # Try to load existing token unless force_login is True
        if not force_login:
            print("Checking for existing authentication...")
            self.token = self.load_token_from_file()
            
            if self.token:
                print("✓ Found saved token, validating...")
                if self.validate_token(self.token):
                    print("✓ Token is valid!")
                    
                    # Always prompt for school selection (user may want to change schools)
                    school_info = self.select_school(self.token)
                    if school_info:
                        # Save the school selection
                        self.load_token_from_file()  # Reload full data
                        with open(self.token_file, 'r') as f:
                            data = json.load(f)
                        self.save_token_to_file(data, school_info)
                    return self.token, school_info
                else:
                    print("✗ Token is expired or invalid")
        
        # Need to login
        print("\nAuthentication required.")
        while True:
            email, password = self.prompt_for_credentials()
            
            if not email or not password:
                print("✗ Email and password are required")
                retry = input("Try again? (y/n): ").lower()
                if retry != 'y':
                    return None, None
                continue
            
            token = self.login(email, password)
            if token:
                # After successful login, select school
                school_info = self.select_school(token)
                if school_info:
                    # Save token with school info
                    with open(self.token_file, 'r') as f:
                        data = json.load(f)
                    self.save_token_to_file(data, school_info)
                return token, school_info
            
            retry = input("\nTry again? (y/n): ").lower()
            if retry != 'y':
                return None, None
        
        return None, None


def get_authenticated_token(force_login=False):
    """
    Convenience function to get a valid token and school info.
    
    Args:
        force_login: If True, force new login even if token exists
        
    Returns:
        Tuple of (token, school_info) or (None, None)
    """
    auth = ProCareAuth()
    return auth.get_valid_token(force_login=force_login)


if __name__ == "__main__":
    # Test authentication
    print("Testing ProCare Authentication\n")
    token, school_info = get_authenticated_token()
    
    if token:
        print(f"\n✓ Authentication successful!")
        print(f"Token: {token[:20]}...")
        if school_info:
            print(f"School: {school_info.get('name')} (ID: {school_info.get('id')})")
    else:
        print("\n✗ Authentication failed")
