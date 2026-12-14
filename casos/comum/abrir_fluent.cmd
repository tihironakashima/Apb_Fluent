@echo off
setlocal EnableExtensions
rem Abre o Fluent 15 2D dupla precisao SERIAL com o ambiente do compilador C,
rem usando como Working Directory a pasta do caso (%1).
rem Mesma deteccao de compilador e mesmos /FI do Iniciar.cmd do pacote v1.
rem AJUSTE FLUENT_EXE se a sua instalacao for diferente.
set "FLUENT_EXE=C:\PROGRA~1\ANSYSI~1\v150\fluent\ntbin\win64\fluent.exe"
set "PASTA=%~1"
if "%PASTA%"=="" set "PASTA=%CD%"
set "apb_vcvars=C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if exist "%apb_vcvars%" goto achou
set "apb_vswhere=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%apb_vswhere%" goto sem_compilador
for /f "usebackq delims=" %%V in (`"%apb_vswhere%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -find VC\Auxiliary\Build\vcvars64.bat`) do set "apb_vcvars=%%V"
if not exist "%apb_vcvars%" goto sem_compilador
:achou
call "%apb_vcvars%" >nul
set "CL=/FImath.h /FIstdio.h /FIstring.h /FIstdlib.h %CL%"
goto abrir
:sem_compilador
echo Compilador C nao encontrado: UDF compilada nao vai funcionar.
echo Casos 02 e 03 usam UDF interpretada e funcionam assim mesmo.
pause
:abrir
if not exist "%FLUENT_EXE%" goto sem_fluent
cd /d "%PASTA%"
echo Abrindo Fluent 2ddp SERIAL em %CD%
start "" "%FLUENT_EXE%" 2ddp
exit /b 0
:sem_fluent
echo Fluent nao encontrado em %FLUENT_EXE%. Edite a linha FLUENT_EXE deste arquivo.
pause
exit /b 1
