# Telegram Cloud Storage App

A "premium" styled web application that allows you to store folders securely on Telegram by encoding them into text files.

## Features
- **Folder Upload**: Recursively reads folders, encodes files to Base64/JSON.
- **Telegram Storage**: Saves the encoded data as a `.txt` file in your private Telegram chat.
- **Restore & Download**: Retrieves the `.txt` from Telegram, decodes it, and zips it back into the original folder structure for download.
- **Modern UI**: Glassmorphism design with dark mode.

## Setup Instructions

### 1. Prerequisites
- Python 3.8+
- A Supabase project
- A Telegram Bot Token & Chat ID

### 2. Installation
1.  **Clone/Open** the project folder.
2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

### 3. Configuration
1.  **Locate the `.env` file**: It is in the root directory of the project (same level as `requirements.txt`).
2.  **Edit the file**: Open it with any text editor (Notepad, VS Code, etc.).
3.  **Add Credentials**: Replace the placeholder text with your actual Supabase values.
    ```env
    SUPABASE_URL=https://your-project-id.supabase.co
    SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
    ```
    *Note: The `SUPABASE_KEY` should be your `anon` / `public` key.*

### 4. Database Setup (Supabase)
Run this SQL in your Supabase SQL Editor to create the `users` table:
```sql
create table public.users (
  user_id uuid not null default gen_random_uuid (),
  created_at timestamp with time zone not null default now(),
  name text null,
  bot_token text null,
  chat_id text null,
  uploaded_files jsonb[] null,
  file_ids text[] null,
  constraint users_pkey primary key (user_id)
) tablespace pg_default;
```

### 5. Running the App
Start the backend server:
```bash
uvicorn backend.main:app --reload
```
The server will start at `http://127.0.0.1:8000`.

### 6. Usage
1.  Open `http://127.0.0.1:8000/static/index.html` in your browser.
2.  **Login**: Enter your Name, Telegram Bot Token, and Chat ID.
    - *Tip*: Send a message to your bot first to ensure it can chat with you.
3.  **Upload**: Drag and drop a folder into the dashboard.
4.  **Restore**: Click on any uploaded file in the list to download the restored ZIP.

## Project Structure
- `backend/` - Python API & Logic
- `static/` - HTML/CSS/JS Frontend
- `requirements.txt` - Python dependencies
- `.env` - Secrets
