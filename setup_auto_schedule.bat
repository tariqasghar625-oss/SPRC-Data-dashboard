@echo off
echo Setting up Automatic Windows Scheduled Task (Every Thursday & Friday at 6:30 PM PKT)...
schtasks /Create /SC WEEKLY /D THU,FRI /ST 18:30 /TN "SPRC_Data_Portal_AutoRefresh" /TR "C:\Users\tariq\anaconda3\python.exe \"%~dp0auto_update_all.py\"" /F
echo Done! SPRC Data Portal will now refresh automatically every Thursday (SBP Reserves) and Friday (PBS SPI).
pause
