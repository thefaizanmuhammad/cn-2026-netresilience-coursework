"""One-time VM2 setup. Run as root with the deployment virtual environment."""
import os
import secrets
import subprocess
from pathlib import Path

from cryptography.fernet import Fernet

os.umask(0o077)
env = Path("/etc/netresilience/api.env")
env.parent.mkdir(mode=0o700, exist_ok=True)
psql = ["runuser", "-u", "postgres", "--", "psql", "-XAt", "-v", "ON_ERROR_STOP=1"]
check = "SELECT 1 FROM pg_roles WHERE rolname='netresilience' UNION SELECT 1 FROM pg_database WHERE datname='netresilience'"
if env.exists() or subprocess.check_output(psql + ["-c", check]).strip():
    raise SystemExit("Existing deployment detected. Preserve the environment file and database.")

password = secrets.token_hex(32)
with env.open("x") as stream:
    stream.write(
        "SERVER_IP=192.168.40.20\nTRUSTED_PROXY_IP=192.168.40.10\nCOOKIE_SECURE=false\n"
        f"DATABASE_URL=postgresql+psycopg2://netresilience:{password}@127.0.0.1:5432/netresilience\n"
        f"JWT_SECRET={secrets.token_urlsafe(48)}\n"
        f"FERNET_KEY={Fernet.generate_key().decode()}\n"
    )

# Send SQL on stdin. Only the generated hexadecimal password is interpolated.
subprocess.run(psql, input=(
    "SET password_encryption = 'scram-sha-256';\n"
    f"CREATE ROLE netresilience LOGIN PASSWORD '{password}';\n"
    "CREATE DATABASE netresilience OWNER netresilience;\n"
), text=True, check=True)
