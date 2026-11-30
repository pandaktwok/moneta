@echo off
rem Liga o ambiente de teste do PandaProject e abre no navegador.
rem Precisa do Docker Desktop aberto. Basta dar dois cliques neste arquivo.
chcp 65001 >nul
cd /d "%~dp0"

docker info >nul 2>&1
if errorlevel 1 (
  echo O Docker Desktop nao esta aberto. Abra o Docker Desktop, espere ele iniciar e rode este arquivo de novo.
  pause
  exit /b 1
)

echo Ligando o ambiente de teste...
docker compose up -d
if errorlevel 1 (
  echo Nao foi possivel ligar o ambiente. Veja a mensagem acima.
  pause
  exit /b 1
)

echo Esperando o programa responder (na primeira vez pode levar varios minutos)...
:espera
curl -s -o nul -w "%%{http_code}" http://crm.localhost:8000/login 2>nul | findstr "200" >nul
if errorlevel 1 (
  timeout /t 5 /nobreak >nul
  goto espera
)

echo Pronto! Abrindo o programa no navegador.
start "" "http://crm.localhost:8000/crm"
echo.
echo A entrada e pelo Janus: abra o Janus e clique em Project Panda.
echo.
echo Para desligar depois: rode "docker compose stop" nesta pasta.
pause
