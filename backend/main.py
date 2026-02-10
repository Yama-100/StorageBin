from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import uvicorn
import shutil
import os
from io import BytesIO

# Import our modules
from backend.database import create_user, get_user_by_token, add_file_to_user, get_user_files, get_user_by_id, supabase_request
from backend.telegram_service import verify_token, send_file, get_file, verify_telegram_file
from backend.encoder import encode_files_to_text
from backend.decoder import decode_text_to_zip

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# CORS for local dev and production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def read_index():
    return FileResponse('static/index.html')

@app.get("/dashboard")
async def read_dashboard():
    return FileResponse('static/dashboard.html')

@app.post("/api/login")
async def login(name: str = Form(...), bot_token: str = Form(...), chat_id: str = Form(...)):
    # 1. Verify with Telegram
    is_valid = verify_token(bot_token, chat_id)
    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid Bot Token or Chat ID")
    
    # 2. Create/Get User in Supabase
    user = create_user(name, bot_token, chat_id)
    if not user:
        raise HTTPException(status_code=500, detail="Database Error")
        
    return {"message": "Login successful", "user": user}

@app.post("/api/upload")
async def upload_folder(
    folder_name: str = Form(...),
    user_id: str = Form(...),
    files: List[UploadFile] = File(...)
):
    print(f"DEBUG: /api/upload hit. Folder: {folder_name}, UserID: {user_id}, Files: {len(files)}")
    try:
        # 1. Read all files
        file_list = []
        for file in files:
            content = await file.read()
            file_list.append({
                "filename": file.filename, # This should be relative path if webkitdirectory is used
                "content": content
            })
        print(f"DEBUG: Read {len(file_list)} files successfully.")
            
        # 2. Encode to .txt
        txt_stream = encode_files_to_text(file_list)
        txt_filename = f"{folder_name}.txt"
        print(f"DEBUG: Encoded to {txt_filename}. Size: {txt_stream.getbuffer().nbytes} bytes.")
        
        # 3. Get user credentials
        user = get_user_by_id(user_id)
        if not user:
            print(f"DEBUG: User not found for ID: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        print(f"DEBUG: User found: {user.get('name')}")
        
        # 4. Upload to Telegram
        print("DEBUG: Sending to Telegram...")
        telegram_file_id = send_file(user['bot_token'], user['chat_id'], txt_stream, txt_filename)
        if not telegram_file_id:
            print("DEBUG: Telegram upload failed (returned None)")
            raise HTTPException(status_code=502, detail="Telegram Upload Failed")
        print(f"DEBUG: Telegram Upload Success. File ID: {telegram_file_id}")
            
        # 5. Save metadata to Supabase
        file_info = {
            "filename": folder_name,
            "size": txt_stream.getbuffer().nbytes, # Approx size of the text file
            "original_file_count": len(files)
        }
        print(f"DEBUG: Saving metadata to Supabase: {file_info}")
        add_file_to_user(user_id, file_info, telegram_file_id)
        print("DEBUG: Metadata saved.")
        
        return {"message": "Upload successful", "file_id": telegram_file_id}
        
    except Exception as e:
        print(f"DEBUG: Upload Endpoint Error: {e}")
        # Print stack trace for deeper debugging if needed
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/files/{user_id}")
async def list_files(user_id: str):
    print(f"DEBUG: /api/files hit for UserID: {user_id}")
    try:
        data = get_user_files(user_id)
        
        # Lists to hold valid files
        valid_uploaded = []
        valid_ids = []
        
        # Check current DB state
        uploaded = data.get("uploaded_files") or []
        ids = data.get("file_ids") or []
        user_bot_token = get_user_by_id(user_id).get('bot_token') # We need token to verify
        
        changes_made = False
        
        files = []
        if uploaded and ids:
            print(f"DEBUG: Processing {len(uploaded)} files...")
            
            for i in range(len(uploaded)):
                if i >= len(ids): break
                
                meta = uploaded[i]
                fid = ids[i]
                
                # 1. Filter corrupt metadata
                print(f"DEBUG: Checking file {i}: {meta}")
                if not isinstance(meta, dict) or "filename" not in meta:
                    print(f"DEBUG: Found corrupt metadata at index {i}. Removing.")
                    changes_made = True
                    continue
                
                # 2. Verify existence on Telegram (Sync)
                telegram_check = verify_telegram_file(user_bot_token, fid)
                
                if not telegram_check:
                    print(f"DEBUG: File {meta.get('filename')} not found on Telegram. Removing.")
                    changes_made = True
                    continue

                # If valid, keep it
                print(f"DEBUG: File {meta.get('filename')} is valid.")
                valid_uploaded.append(meta)
                valid_ids.append(fid)
                
                files.append({
                    "metadata": meta,
                    "telegram_file_id": fid
                })
        
        # 3. Update DB if we cleaned up anything
        if changes_made:
             print("DEBUG: Updating DB with cleaned file list.")
             update_data = {
                "uploaded_files": valid_uploaded,
                "file_ids": valid_ids
             }
             supabase_request("PATCH", "user", data=update_data, params={"id": f"eq.{user_id}"})
             
        print(f"DEBUG: Returning {len(files)} valid files.")
        return {"files": files}
    except Exception as e:
        print(f"ERROR: list_files failed: {e}")
        import traceback
        traceback.print_exc()
        return {"files": []}
# Note: need verify_telegram_file helper in telegram_service or import logic here


@app.get("/api/restore/{user_id}/{file_id}")
async def restore_file(user_id: str, file_id: str):
    print(f"DEBUG: /api/restore hit. UserID: {user_id}, FileID: {file_id}")
    try:
        # 1. Fetch user for token
        user = get_user_by_id(user_id)
        if not user:
             print(f"DEBUG: User not found: {user_id}")
             raise HTTPException(status_code=404, detail="User not found")
        
        print(f"DEBUG: User found: {user.get('name')}")
        
        # 2. Fetch from Telegram
        print("DEBUG: Fetching file from Telegram...")
        file_content_stream = get_file(user['bot_token'], file_id)
        if not file_content_stream:
            print("DEBUG: Failed to get file from Telegram")
            raise HTTPException(status_code=502, detail="Failed to retrieve file from Telegram")
        print(f"DEBUG: File fetched. Size: {file_content_stream.getbuffer().nbytes} bytes")
            
        # 3. Decode
        print("DEBUG: Decoding file...")
        zip_stream = decode_text_to_zip(file_content_stream)
        if not zip_stream:
             print("DEBUG: Decoding failed")
             raise HTTPException(status_code=500, detail="Decoding failed")
        print("DEBUG: Decoding successful. Returning ZIP.")
             
        # 4. Return as ZIP download
        return Response(
            content=zip_stream.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=restored_folder.zip"}
        )
    except Exception as e:
        print(f"ERROR: restore_file failed: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
