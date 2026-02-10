@echo off
echo Starting Telegram Storage Backend...
uvicorn backend.main:app --reload
pause
