import json
import base64
import zipfile
from io import BytesIO

def decode_text_to_zip(text_stream: BytesIO) -> BytesIO:
    """
    Takes a text stream (containing the JSON), decodes it, and returns a ZIP stream.
    """
    try:
        # Read the JSON string
        json_str = text_stream.read().decode('utf-8')
        folder_data = json.loads(json_str)
        
        # Create a new ZIP in memory
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for filename, b64_content in folder_data.items():
                # Decode base64 back to binary
                file_content = base64.b64decode(b64_content)
                zf.writestr(filename, file_content)
        
        zip_buffer.seek(0)
        return zip_buffer
        
    except Exception as e:
        print(f"Error decoding file: {e}")
        return None
