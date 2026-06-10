@echo off
title YOLOv8 Weapon Training
cd /d "C:\Users\XD GAMING\Downloads\Kimi_Agent_Full Project Code Generation\app\ml_pipeline"
set POLARS_SKIP_CPU_CHECK=1
echo.
echo =============================================
echo   Starting Weapon Detector Training
echo =============================================
echo.
python direct_train.py > training_log.txt 2>&1
type training_log.txt
echo.
echo =============================================
if %errorlevel% neq 0 (
    echo   TRAINING FAILED - see error above
    echo   Full log saved to: training_log.txt
) else (
    echo   TRAINING FINISHED SUCCESSFULLY
)
echo =============================================
echo.
pause