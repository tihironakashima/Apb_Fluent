@echo off
setlocal EnableExtensions
title APB - preparar simulacao
cd /d "%~dp0"
set "apb_vcvars=C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if exist "%apb_vcvars%" goto compiler_found
set "apb_vswhere=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%apb_vswhere%" goto compiler_missing
for /f "usebackq delims=" %%V in (`"%apb_vswhere%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -find VC\Auxiliary\Build\vcvars64.bat`) do set "apb_vcvars=%%V"
if not exist "%apb_vcvars%" goto compiler_missing
:compiler_found
call "%apb_vcvars%"
if errorlevel 1 goto compiler_missing
rem Protege tambem udf_names.c do conflito Fluent 15 / SDK moderno.
set "CL=/FImath.h /FIstdio.h /FIstring.h /FIstdlib.h %CL%"
goto python
:compiler_missing
echo Ambiente C++ nao encontrado. O painel ainda pode PREPARAR os arquivos.
echo Para compilar no Fluent, configure o Visual C++ antes de abrir a simulacao.
:python
where py >nul 2>nul
if errorlevel 1 goto python_exe
py -3 "%~dp0preparar.py" %*
if errorlevel 1 goto failed
exit /b 0
:python_exe
where python >nul 2>nul
if errorlevel 1 goto python_missing
python "%~dp0preparar.py" %*
if errorlevel 1 goto failed
exit /b 0
:python_missing
echo Python 3.9 ou superior nao encontrado. Instale com Tcl/Tk e Python Launcher.
:failed
pause
exit /b 1
