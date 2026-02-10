import os
import json
import base64
from io import BytesIO
import zipfile

def encode_files_to_text(files: list) -> (BytesIO, str):
    """
    Takes a list of file objects (filename, content_bytes).
    Returns a BytesIO of the encoded text file.
    """
    folder_data = {}
    
    for file in files:
        # Encode binary content to base64 string
        b64_content = base64.b64encode(file["content"]).decode('utf-8')
        folder_data[file["filename"]] = b64_content
    
    # Convert dictionary to JSON string
    json_str = json.dumps(folder_data)
    
    # Return as BytesIO
    return BytesIO(json_str.encode('utf-8'))
