@echo off
setlocal
py -3.12 -m venv .venv
call .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
pyinstaller --noconfirm --clean --windowed --name ProvisionBilling --collect-all customtkinter app.py
echo Built dist\ProvisionBilling\ProvisionBilling.exe
