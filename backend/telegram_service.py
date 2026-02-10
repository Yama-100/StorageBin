import requests
from io import BytesIO

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/{method}"

def verify_token(token: str, chat_id: str) -> bool:
    """
    Verifies the bot token and chat_id by sending a test message.
    """
    url = TELEGRAM_API_URL.format(token=token, method="sendMessage")
    payload = {
        "chat_id": chat_id,
        "text": "🔐 Telegram Storage: Login Verification Successful!"
    }
    try:
        response = requests.post(url, json=payload)
        return response.ok
    except Exception as e:
        print(f"Error verifying token: {e}")
        return False

def send_file(token: str, chat_id: str, file_stream: BytesIO, filename: str) -> str:
    """
    Uploads a file to Telegram and returns the file_id.
    """
    url = TELEGRAM_API_URL.format(token=token, method="sendDocument")
    files = {
        "document": (filename, file_stream, "text/plain")
    }
    data = {
        "chat_id": chat_id,
        "caption": f"📁 Storage Backup: {filename}"
    }
    
    try:
        response = requests.post(url, files=files, data=data)
        if response.ok:
            result = response.json()
            # Depending on file type, the structure might vary, but for documents:
            return result["result"]["document"]["file_id"]
        else:
            print(f"Failed to send file: {response.text}")
            return None
    except Exception as e:
        print(f"Error sending file: {e}")
        return None

def get_file(token: str, file_id: str) -> BytesIO:
    """
    Retrieves a file from Telegram using its file_id.
    """
    # 1. Get file path
    url_info = TELEGRAM_API_URL.format(token=token, method="getFile")
    try:
        response = requests.post(url_info, json={"file_id": file_id})
        if not response.ok:
             print(f"Failed to get file info: {response.text}")
             return None
        
        file_path = response.json()["result"]["file_path"]
        
        # 2. Download file content
        download_url = f"https://api.telegram.org/file/bot{token}/{file_path}"
        file_response = requests.get(download_url)
        
        if file_response.ok:
            return BytesIO(file_response.content)
        else:
            print(f"Failed to download file content: {file_response.text}")
            return None
            
    except Exception as e:
        print(f"Error getting file: {e}")
        return None

def verify_telegram_file(token: str, file_id: str) -> bool:
    """
    Checks if a file exists on Telegram (without downloading content).
    """
    url = TELEGRAM_API_URL.format(token=token, method="getFile")
    try:
        print(f"DEBUG: Verifying file {file_id}...")
        response = requests.post(url, json={"file_id": file_id})
        is_ok = response.ok
        print(f"DEBUG: Telegram verification result: {is_ok} (Status: {response.status_code})")
        if not is_ok:
             print(f"DEBUG: Telegram Error: {response.text}")
        return is_ok
    except Exception as e:
        print(f"DEBUG: Verification exception: {e}")
        return False
