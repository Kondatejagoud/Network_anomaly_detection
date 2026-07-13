@echo off
REM Network Traffic Anomaly Detection - Quick Run Script

echo ========================================
echo Network Traffic Anomaly Detection
echo ========================================
echo.

:menu
echo Select an option:
echo 1. Run anomaly detection (train models)
echo 2. Start API server
echo 3. Run tests
echo 4. Generate synthetic test data
echo 5. View latest results
echo 6. Docker build and run
echo 7. Exit
echo.

set /p choice="Enter choice (1-7): "

if "%choice%"=="1" goto detect
if "%choice%"=="2" goto api
if "%choice%"=="3" goto test
if "%choice%"=="4" goto generate
if "%choice%"=="5" goto results
if "%choice%"=="6" goto docker
if "%choice%"=="7" goto end

echo Invalid choice. Please try again.
echo.
goto menu

:detect
echo.
echo Running anomaly detection...
python src\anomaly_detector.py
echo.
echo Detection complete! Check outputs\ directory for results.
pause
goto menu

:api
echo.
echo Starting API server on http://localhost:8000
echo API docs available at http://localhost:8000/docs
echo Press Ctrl+C to stop
python src\api.py
pause
goto menu

:test
echo.
echo Running tests...
pytest tests\ -v --cov=src --cov-report=html
echo.
echo Tests complete! Open htmlcov\index.html for coverage report.
pause
goto menu

:generate
echo.
echo Generating synthetic test data...
python src\data_generator.py
echo.
echo Test data generated in test_data\ directory.
pause
goto menu

:results
echo.
echo Opening latest results directory...
for /f "delims=" %%i in ('dir /b /ad /o-d outputs\') do (
    set latest=%%i
    goto :found
)
:found
if defined latest (
    explorer outputs\%latest%
    echo Opened outputs\%latest%
) else (
    echo No results found. Run detection first.
)
pause
goto menu

:docker
echo.
echo Building Docker image...
docker build -t anomaly-detector -f deployment\Dockerfile .
if errorlevel 1 (
    echo Docker build failed!
    pause
    goto menu
)
echo.
echo Starting Docker container...
docker run -d -p 8000:8000 -v %cd%\outputs:/app/outputs --name anomaly-detector anomaly-detector
echo.
echo Container started! API available at http://localhost:8000
echo To stop: docker stop anomaly-detector
echo To remove: docker rm anomaly-detector
pause
goto menu

:end
echo.
echo Goodbye!
exit /b 0
