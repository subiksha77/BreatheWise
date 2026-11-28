@echo off
cd /d "%~dp0"
python direct_test.py > test_result.txt 2>&1
type test_result.txt
