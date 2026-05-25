@echo off
set "HTTP_PROXY=http://127.0.0.1:7897"
set "HTTPS_PROXY=http://127.0.0.1:7897"
set "ALL_PROXY=http://127.0.0.1:7897"
set "NO_PROXY=localhost,127.0.0.1,::1"
set "http_proxy=http://127.0.0.1:7897"
set "https_proxy=http://127.0.0.1:7897"
set "all_proxy=http://127.0.0.1:7897"
set "no_proxy=localhost,127.0.0.1,::1"

if "%~1"=="" (
  echo Proxy enabled for commands launched from this window: %HTTP_PROXY%
  cmd /k
) else (
  %*
)
