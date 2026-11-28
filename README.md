# NetResilience

**Network Resilience and Transport Performance Testing Platform**

A Computer Networks semester project designed to investigate how network conditions affect real TCP and UDP communication through controlled experiments, custom socket programming, and packet-level analysis.

> **Project status:** Phase 1 repository structure is in place. The networking programs and API are planned.

## Phase 1 repository layout

| Directory | Purpose |
| --- | --- |
| `backend/app/` | FastAPI application and PostgreSQL integration |
| `sockets/` | Course TCP server and client for the four connection tests |
| `network_engine/` | Standalone NetResilience TCP and UDP measurement programs |
| `tests/` | Repeatable checks for implemented features |
| `docs/` | [Phase 1 progress and evidence](docs/progress.md) |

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

## Development Roadmap

- [ ] Finalize project scope and architecture.
- [ ] Complete the official backend, database, authentication, and socket requirements.
- [ ] Establish the isolated Linux network topology.
- [ ] Implement and test the TCP/UDP networking engine.
- [ ] Integrate network impairments, metrics, and packet capture.
- [ ] Build the experiment management API and Vue dashboard.
- [ ] Complete security, deployment, and containerization requirements.
- [ ] Validate results, prepare documentation, and rehearse the final demonstration.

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

## Getting Started

Installation instructions, experiment commands, and reproducible test configurations will be added once the initial implementation is available.

## Intended Use

NetResilience is an educational network engineering project for authorized experiments in isolated environments. It is not intended for generating disruptive traffic against public or third-party networks.
