@echo off
REM Roda a rotina diaria do bot. Use no Agendador de Tarefas do Windows.
cd /d "%~dp0"
if not exist saida mkdir saida
call .venv\Scripts\activate.bat
python main.py diario >> saida\log_diario.txt 2>&1
