# NetResilience

**Network Resilience and Transport Performance Testing Platform**

A Computer Networks semester project designed to investigate how network conditions affect real TCP and UDP communication through controlled experiments, custom socket programming, and packet-level analysis.

## Repository layout

| Directory | Purpose |
| --- | --- |
| `backend/app/` | FastAPI application and PostgreSQL integration |
| `sockets/` | Course TCP server and client for the four connection tests |
| `network_engine/` | Standalone NetResilience TCP and UDP measurement programs |
| `tests/` | Repeatable checks for implemented features |
| `docs/` | [Project notes and evidence](docs/progress.md) |

## Windows setup

From the repository root, create a Python 3.12 virtual environment and install the backend dependencies.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

On a new checkout, copy the configuration template once.

```powershell
Copy-Item .env.example .env
```

Set `SERVER_IP` to the host laptop's LAN IPv4 address and fill in the local PostgreSQL password in `DATABASE_URL`. Generate private values for `JWT_SECRET` and `FERNET_KEY`, respectively, with the following commands and paste each result into your local `.env`.

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
.\.venv\Scripts\python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### Local database

Install PostgreSQL 16 and configure it to listen on `127.0.0.1:5432`. As a PostgreSQL administrator, create a login role named `netresilience` with the password from your local `DATABASE_URL`, then create a database named `netresilience` owned by that role. Start PostgreSQL and run the following from the repository root.

```powershell
.\.venv\Scripts\python.exe -m backend.app.database
.\.venv\Scripts\python.exe -m backend.app.models
```

The first command checks database connectivity. The second creates the tables if they are missing.

### Run the API

With PostgreSQL running and its tables created, start FastAPI from the repository root.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers
```

Open [API docs](http://127.0.0.1:8000/docs) for the request schemas. Health and connection information live at `/api/v1/health` and `/api/v1/whoami`.

In the API docs, register and log in with an email and password using the `/api/v1/auth` routes. The browser stores the login cookie and sends it to protected routes such as `/api/v1/auth/me` and `/api/v1/records`. Each experiment profile belongs to the signed-in user.

### Run a TCP measurement

From the repository root, start the receiver in one terminal and run the sender in a second terminal.

```powershell
python network_engine/tcp_server.py
```

```powershell
python network_engine/tcp_client.py 127.0.0.1 --bytes 1048576
```

The sender reports a one-byte application round trip and payload goodput measured through the receiver's confirmation. The measurement receiver listens on port 9001. Press Ctrl+C in its terminal to stop it.

### Run a UDP measurement

Start the receiver in one terminal and send probes from a second terminal.

```powershell
python network_engine/udp_server.py
```

```powershell
python network_engine/udp_client.py 127.0.0.1 --count 20 --bytes 256
```

The receiver listens on UDP port 9002. The sender reports application RTT for replies received within 250 ms. The missed-reply rate covers the whole round trip, so a missed reply can reflect loss in either direction or a late reply.

## Overview

Applications that perform well under ideal network conditions may become slow or unreliable when exposed to latency, packet loss, congestion, or limited bandwidth.

NetResilience aims to provide an isolated, reproducible environment in which users can introduce these conditions, execute network experiments, and analyze the resulting transport-layer behavior using real measurements.

Unlike a conventional network monitoring dashboard, NetResilience is designed to actively test network behavior rather than only observe it.

## Planned Features

- Custom TCP and UDP client-server communication using Python sockets.
- Isolated virtual network topology with separate IPv4 subnets and a virtual router.
- Controlled latency, packet loss, bandwidth restrictions, and congestion experiments.
- Measurement of round-trip time, application goodput, UDP datagram loss, and TCP retransmissions.
- Packet capture and analysis using Wireshark and tcpdump.
- Experiment configuration, execution, history, and baseline comparisons.
- Secure web interface with JWT authentication, role-based access control, password hashing, and encrypted sensitive data.
- Linux VM deployment and Docker-based application deployment.

## Proposed Architecture

```mermaid
flowchart TD
    U[User] -->|HTTPS| N[Nginx]
    N --> F[Vue Frontend]
    N --> A[FastAPI Backend]
    A --> D[(PostgreSQL)]
    A --> J[Experiment Manager]
    J --> W[Restricted Experiment Worker]
    subgraph LAB[Isolated Linux Experiment Network]
        C[TCP / UDP Sender] <-->|Test traffic| R[Virtual Router / tc-netem]
        R <-->|Test traffic| S[TCP / UDP Receiver]
        R --> P[Packet Capture]
    end
    W --> C
    W --> R
    W --> S
    W --> P
    W --> M[Metrics and Analysis]
    M --> A
```

The management application and experimental network will be separated so that network impairments do not disrupt the control plane. Experiments will be restricted to authorized, isolated endpoints.

## Planned Technology Stack

| Component | Technology |
| --- | --- |
| Networking engine | Python 3.12, standard socket module |
| Network emulation | Linux network namespaces, virtual Ethernet, iproute2, tc/netem |
| Packet analysis | Wireshark, tcpdump |
| Benchmark validation | iperf3 |
| Backend | FastAPI, SQLAlchemy |
| Frontend | Vue 3, Vite, Vue Router, native Fetch API |
| Database | PostgreSQL 16 |
| Security | PyJWT, bcrypt, Fernet, HTTPS |
| Deployment | Nginx, Gunicorn/Uvicorn, systemd, Docker Compose |
| Version control | Git and GitHub |

## Computer Networks Concepts

- TCP/IP model and encapsulation
- Application-layer protocols and client-server architecture
- TCP and UDP socket programming
- IPv4 addressing, subnetting, ARP, and routing
- Reliable data transfer, acknowledgments, and retransmissions
- Flow control, congestion control, and queueing
- Latency, packet loss, throughput, and goodput
- Network isolation, authentication, encryption, and firewalls

## Academic Information

| | |
| --- | --- |
| University | Information Technology University (ITU), Lahore |
| Program | BS Computer Science |
| Course | CS165 – Computer Networks |
| Semester | Fall 2026 |
| Instructor | Dr. Anam Zahid |
| Group | 7 |
| Team | BSCS25040, BSCS25133 |

## Intended Use

NetResilience is an educational network engineering project for authorized experiments in isolated environments. It is not intended for generating disruptive traffic against public or third-party networks.
