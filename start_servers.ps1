Start-Process "python" -ArgumentList "-m uvicorn src.api.main:app --host 127.0.0.1 --port 8000" -WindowStyle Normal
Start-Sleep -Seconds 2
Start-Process "python" -ArgumentList "-m streamlit run frontend/app.py" -WindowStyle Normal
