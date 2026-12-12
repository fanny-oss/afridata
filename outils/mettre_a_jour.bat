@echo off
rem AfriData : telecharge les donnees et recalcule les projections.
rem Double-cliquez sur ce fichier. Le journal est ecrit dans data\cache\journal.txt
cd /d "%~dp0.."
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt > data\cache\journal.txt 2>&1
echo === COLLECTE === >> data\cache\journal.txt
python -m src.collecte >> data\cache\journal.txt 2>&1
echo === PROJECTIONS === >> data\cache\journal.txt
python -m src.projections >> data\cache\journal.txt 2>&1
echo === TESTS === >> data\cache\journal.txt
python -m pytest -q >> data\cache\journal.txt 2>&1
echo === FINI === >> data\cache\journal.txt
