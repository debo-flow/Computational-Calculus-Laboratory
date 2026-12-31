@echo off
setlocal
set MPLBACKEND=Agg
python app.py %*
