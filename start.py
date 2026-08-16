"""
CSV Insight AI - Single Command Launcher
Inicia o backend (FastAPI com venv) e o frontend (Vite React) num único processo.
Limpa automaticamente portas em uso (8000 e 5173) antes de iniciar.
"""
import sys
import time
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).parent.resolve()
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
VENV_PYTHON = BACKEND_DIR / "venv" / "Scripts" / "python.exe"


def free_port(port: int):
    """Liberta a porta especificada se estiver em uso por outro processo."""
    try:
        output = subprocess.check_output(
            f"netstat -ano | findstr :{port}", shell=True
        ).decode()
        pids_killed = set()
        for line in output.strip().splitlines():
            parts = line.split()
            if len(parts) >= 5 and "LISTENING" in parts:
                pid = parts[-1]
                if pid != "0" and pid not in pids_killed:
                    print(f"A libertar porta {port} (a encerrar processo PID {pid})...")
                    subprocess.run(f"taskkill /F /PID {pid}", shell=True, capture_output=True)
                    pids_killed.add(pid)
    except Exception:
        pass


if not VENV_PYTHON.exists():
    print(f"ERRO: Ambiente virtual não encontrado em: {VENV_PYTHON}")
    sys.exit(1)

print("========================================================")
print("        Iniciando CSV Insight AI Platform")
print("========================================================")

# Libertar portas se estiverem ocupadas de sessões anteriores
free_port(8000)
free_port(5173)

print("\n  - Frontend UI:  http://localhost:5173")
print("  - Backend API:  http://127.0.0.1:8000")
print("  - Swagger Docs: http://127.0.0.1:8000/docs")
print("========================================================")
print("\nA iniciar processos...\n")

# Processo 1: Backend FastAPI com o Python do venv
backend_cmd = [
    str(VENV_PYTHON),
    "-m",
    "uvicorn",
    "app.main:app",
    "--reload",
    "--host",
    "127.0.0.1",
    "--port",
    "8000",
]
backend_proc = subprocess.Popen(backend_cmd, cwd=str(BACKEND_DIR))

# Processo 2: Frontend Vite
frontend_cmd = ["cmd.exe", "/c", "npm run dev"]
frontend_proc = subprocess.Popen(frontend_cmd, cwd=str(FRONTEND_DIR))

try:
    # Manter ambos a correr enquanto nenhum tiver falhado
    while True:
        time.sleep(1)
        if backend_proc.poll() is not None and frontend_proc.poll() is not None:
            break
except KeyboardInterrupt:
    print("\nEncerrando servidores...")

try:
    backend_proc.terminate()
    frontend_proc.terminate()
except Exception:
    pass

print("Servidores encerrados.")
