@echo off
rem AfriData : lance l'application dans le navigateur (http://localhost:8501).
rem Double-cliquez sur ce fichier. Fermez cette fenetre pour arreter l'application.
cd /d "%~dp0.."
call .venv\Scripts\activate.bat
streamlit run app.py
