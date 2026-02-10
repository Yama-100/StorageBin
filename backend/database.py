import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")

print(f"DEBUG: SUPABASE_URL loaded: {bool(url)}")
print(f"DEBUG: SUPABASE_KEY loaded: {bool(key)}")

# Simple wrapper using requests
def supabase_request(method, endpoint, data=None, params=None):
    if not url or not key:
        print("[ERROR] Supabase credentials missing")
        return None
        
    api_url = f"{url}/rest/v1/{endpoint}"
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "return=representation" # To get data back after insert/update
    }
    
    try:
        print(f"DEBUG: Request to {api_url} | Method: {method}")
        if method == "GET":
            response = requests.get(api_url, headers=headers, params=params)
        elif method == "POST":
            response = requests.post(api_url, headers=headers, json=data)
        elif method == "PATCH":
            response = requests.patch(api_url, headers=headers, json=data, params=params)
        
        print(f"DEBUG: Response Status: {response.status_code}")
        if not response.ok:
            print(f"DEBUG: Response Error Body: {response.text}")
            
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"[ERROR] Request failed: {e}")
        return None

# We don't need a global client object anymore
supabase = True # Just to pass the "if not supabase" checks for now, or we remove them.


def get_user_by_token(bot_token: str, chat_id: str):
    """
    Fetch a user from Supabase by their bot token and chat_id.
    """
    params = {
        "bot_token": f"eq.{bot_token}",
        "chat_id": f"eq.{chat_id}",
        "select": "*"
    }
    data = supabase_request("GET", "user", params=params)
    if data and len(data) > 0:
        return data[0]
    return None

def create_user(name: str, bot_token: str, chat_id: str):
    """
    Create a new user in Supabase.
    """
    if not supabase:
        print("[ERROR] Supabase not initialized.")
        return None

    # Check if user exists to avoid duplicates or handle upsert if preferred
    existing = get_user_by_token(bot_token, chat_id)
    if existing:
        return existing
    
    data = {
        "name": name,
        "bot_token": bot_token,
        "chat_id": chat_id,
        "uploaded_files": [],
        "file_ids": []
    }
    print(f"DEBUG: Attempting to insert user: {data}")
    result = supabase_request("POST", "user", data=data)
    if result:
        print(f"DEBUG: Insert response with data")
        return result[0]
    else:
        print("DEBUG: No data returned from insert.")
        return None

def add_file_to_user(user_id: str, file_info: dict, telegram_file_id: str):
    """
    Add a file to the user's uploaded_files list.
    file_info: dict containing filename, size, etc.
    telegram_file_id: string file_id from Telegram.
    """
    if not supabase:
        print("[ERROR] Supabase not initialized.")
        return

    # 1. Fetch current user data
    params = {"id": f"eq.{user_id}", "select": "uploaded_files,file_ids"}
    user_data_list = supabase_request("GET", "user", params=params)
    
    if not user_data_list:
        print("User not found for file update")
        return
        
    user_data = user_data_list[0]
    
    current_files = user_data.get("uploaded_files")
    current_ids = user_data.get("file_ids")

    # Debug types
    print(f"DEBUG: current_files type: {type(current_files)}, value: {current_files}")

    # Parse JSON if string
    if isinstance(current_files, str):
        try:
            current_files = json.loads(current_files)
        except json.JSONDecodeError:
            current_files = []
    
    if isinstance(current_ids, str):
        try:
            current_ids = json.loads(current_ids)
        except json.JSONDecodeError:
            current_ids = []

    if not isinstance(current_files, list): current_files = []
    if not isinstance(current_ids, list): current_ids = []
    
    # 2. Append new file
    current_files.append(file_info)
    current_ids.append(telegram_file_id)
    
    # 3. Update user
    update_data = {
        "uploaded_files": current_files,
        "file_ids": current_ids
    }
    supabase_request("PATCH", "user", data=update_data, params={"id": f"eq.{user_id}"})

def get_user_files(user_id: str):
    print(f"DEBUG: Fetching files for user_id: {user_id}")
    params = {"id": f"eq.{user_id}", "select": "uploaded_files,file_ids"}
    data = supabase_request("GET", "user", params=params)
    print(f"DEBUG: Raw DB response for files: {data}")
    if data:
        user_data = data[0]
        # Ensure we parse JSON strings if necessary (PostgREST sometimes returns strings for arrays/json)
        if isinstance(user_data.get("uploaded_files"), str):
            try:
                user_data["uploaded_files"] = json.loads(user_data["uploaded_files"])
            except:
                user_data["uploaded_files"] = []
        
        if isinstance(user_data.get("file_ids"), str):
            try:
                user_data["file_ids"] = json.loads(user_data["file_ids"])
            except:
                user_data["file_ids"] = []
                
        return user_data
    return {"uploaded_files": [], "file_ids": []}

def get_user_by_id(user_id: str):
    """
    Fetch a user from Supabase by their id.
    """
    params = {
        "id": f"eq.{user_id}", 
        "select": "*"
    }
    data = supabase_request("GET", "user", params=params)
    if data and len(data) > 0:
        return data[0]
    return None
