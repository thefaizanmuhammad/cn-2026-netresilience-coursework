# NetResilience progress

## Phase 2

[Report](phase-2/NetResilience-Phase-2.pdf) · [Local setup](../README.md#windows-setup) · [VM deployment](phase-2/deployment.md)

| Test | Result | Evidence |
| --- | --- | --- |
| Local integration | Two accounts saved TCP and UDP profiles. Cross-account requests returned 404. | [Local screenshots](phase-2/evidence/local/) |
| Network | Both guests exchanged pings and VM1 resolved api.lab.local. | [Network captures and exports](phase-2/evidence/network/) |
| Deployment | Login, password change and logout passed. The saved row survived both reboots. | [Browser log](phase-2/evidence/deployment/browser.txt) |
| Service checks | The home page, health and whoami returned HTTP 200 through VM1. | [Final checks](phase-2/evidence/deployment/final-smoke.txt) |

<details>
<summary>Report figures and original evidence</summary>

| Figures | Direct captures |
|---|---|
| 1–2 | Addresses on [web](phase-2/evidence/network/web-address.png) and [api](phase-2/evidence/network/api-address.png) |
| 3–4 | Links, routes and neighbours on [web](phase-2/evidence/network/web-routes.png) and [api](phase-2/evidence/network/api-routes.png) |
| 5–7 | [Web to API](phase-2/evidence/network/web-ping.png), [API to web](phase-2/evidence/network/api-ping.png) and [local name resolution](phase-2/evidence/network/web-resolution.png) |
| 8–9 | Listening services on [api](phase-2/evidence/deployment/api-listeners.png) and [web](phase-2/evidence/deployment/web-listeners.png) |
| 10–11 | [Login](phase-2/evidence/deployment/chrome-login.png) and [profile form](phase-2/evidence/deployment/profile-form.png) |
| 12 | [Saved profile after reboot](phase-2/evidence/deployment/profiles-after-reboot.png) |
| 13 | [Nginx](phase-2/evidence/deployment/nginx.png) |
| 14–15 | [Health](phase-2/evidence/deployment/chrome-health.png) and [whoami](phase-2/evidence/deployment/chrome-whoami.png) through VM1 |
| 16 | [Backend TCP peer and forwarded addresses](phase-2/evidence/deployment/tcp-peer.png) |

The [deployment folder](phase-2/evidence/deployment/) contains the original screenshots, HTTP responses and service logs. Files named `chrome-*` include the address bar. The other browser images show only the viewport. Guest console captures show the hostname.

</details>

<details>
<summary>Phase 2 requirements and verification</summary>

### Sections 1 and 2 — Architecture and fixed stack

| Requirement | Finding | Support |
|---|---|---|
| Two machines, plain HTTP, browser contacts VM1 only | Verified | [Browser origins](phase-2/evidence/deployment/browser.txt), [Windows connections](phase-2/evidence/deployment/host-http.txt) |
| Python socket programs | Inspected | [Course TCP](../sockets/server.py), [TCP measurements](../network_engine/tcp_client.py), [UDP measurements](../network_engine/udp_client.py) |
| Vue 3, Vite, Vue Router and native fetch | Inspected | [Packages](../frontend/package.json), [router](../frontend/src/router/index.js), [fetch](../frontend/src/services/api.js) |
| Python 3.12, FastAPI, PyJWT, bcrypt, Fernet and python-dotenv | Verified | [Installed versions](../deployment/requirements-linux.lock), [worker start](phase-2/evidence/deployment/api-install.txt) |
| PostgreSQL 16, SQLAlchemy and psycopg2-binary | Verified | [Database configuration](../backend/app/database.py), [cluster and listener](phase-2/evidence/deployment/api-after-reboot.txt), [tables](phase-2/evidence/deployment/postgres.txt) |
| Nginx, Gunicorn with Uvicorn, systemd and API port 8000 | Verified | [VM1 listeners](phase-2/evidence/deployment/web-listeners.png), [VM2 listeners](phase-2/evidence/deployment/api-listeners.png), [worker](../deployment/worker.py) |
| Single repository, .env ignored | Inspected | [Git exclusions](../.gitignore), [placeholder template](../.env.example). The private environment file is excluded. |
| Docker and Compose | Outside Phase 2 | The stack table places containers in Phase 3. |

### Sections 3.1 and 3.2 — Frontend and local integration

| Requirement | Finding | Support |
|---|---|---|
| Registration, login and password change | Verified | [Shared form](../frontend/src/components/AccountForm.vue), [browser results](phase-2/evidence/deployment/browser.txt) |
| Authenticated profile form with at least three fields | Verified | [All seven fields](../frontend/src/views/CreateProfileView.vue), [form](phase-2/evidence/deployment/profile-form.png), [validation](phase-2/evidence/local/validation.png) |
| POST and GET records, persistent listing | Verified | [Service](../frontend/src/services/records.js), [list](../frontend/src/views/ProfilesView.vue), [post-reboot record](phase-2/evidence/deployment/profiles-after-reboot.png) |
| Relative /api/v1 URLs, no frontend secrets or cryptography | Inspected | [API client](../frontend/src/services/api.js), [auth endpoints](../frontend/src/services/auth.js), [server encryption](../backend/app/records.py) |
| Login cookie and GET /api/v1/auth/me for identity and role | Verified | [Session management](../frontend/src/composables/useAuth.js), [HttpOnly and role assertions](phase-2/evidence/deployment/browser.txt) |
| Local Vite proxy /api to 127.0.0.1:8000 without extra CORS | Verified | [Vite configuration](../frontend/vite.config.js), [local checks](../README.md#browser-tests) |
| Laptop frontend and backend work together | Verified | [Test runner](../tests/local-flow.cjs), [saved list](phase-2/evidence/local/profiles.png), [other account](phase-2/evidence/local/second-account.png) |
| COOKIE_SECURE=false on lab HTTP | Verified | [Server cookie logic](../backend/app/auth.py), [deployment generator](../deployment/postgresql/bootstrap.py), [cookie assertions](../tests/deployed-flow.cjs) |
| Production build and dist transfer to VM1 | Verified | [Build output](phase-2/evidence/deployment/build.txt), [SCP procedure](phase-2/deployment.md), [served bundle](phase-2/evidence/deployment/final-smoke.txt) |

### Sections 3.3 through 3.6 — VM deployment

| Requirement | Finding | Support |
|---|---|---|
| Lower roll BSCS25040, 192.168.40.0/24, host .1, DHCP disabled | Verified | [VirtualBox export](phase-2/evidence/network/host-only.txt), [address table](phase-2/deployment.md#addressing) |
| Ubuntu Server 24.04, no desktop, paired NAT and host-only interfaces | Verified | [Provisioning](phase-2/deployment.md#addressing), [adapter export](phase-2/evidence/network/adapters.txt), [VM1 OS](phase-2/evidence/network/web-address.png), [VM2 OS](phase-2/evidence/network/api-address.png) |
| BSCS25040-web .10/24 and BSCS25040-api .20/24, static netplan and no host-only gateway | Verified | [Web netplan](../deployment/netplan/BSCS25040-web.yaml), [API netplan](../deployment/netplan/BSCS25040-api.yaml), [web routes](phase-2/evidence/network/web-routes.png), [API routes](phase-2/evidence/network/api-routes.png) |
| VM1 hosts mapping and ping by name | Verified | [hosts, getent and ping](phase-2/evidence/network/web-resolution.png) |
| Persistent Gunicorn and Uvicorn at 192.168.40.20:8000 | Verified | [Unit](../deployment/systemd/netresilience.service), [journal](phase-2/evidence/deployment/backend-log.txt) |
| PostgreSQL localhost and app role limited to 127.0.0.1/32 using SCRAM | Verified | [HBA rules](../deployment/postgresql/pg_hba.lab.conf), [live rules and client address](phase-2/evidence/deployment/postgres.txt) |
| Backend connects over loopback TCP | Verified | [pg_stat_activity](phase-2/evidence/deployment/postgres.txt) |
| Nginx serves /var/www/app on port 80 and falls back to index.html | Verified | [Active site](phase-2/evidence/deployment/nginx.png), [deep-link refresh](phase-2/evidence/deployment/browser.txt) |
| Proxy /api/ to api.lab.local:8000 preserving path, Host, X-Real-IP and X-Forwarded-For | Verified | [Site](../deployment/nginx/lab), [headers](phase-2/evidence/deployment/backend-log.txt) |
| /whoami through VM1 with original peer preserved | Verified | [JSON](phase-2/evidence/deployment/whoami.json), [proxy settings](../deployment/worker.py), [journal](phase-2/evidence/deployment/tcp-peer.png) |

### Sections 4 through 6 — Report and completion checks

| Required evidence or outcome | Finding | Location |
|---|---|---|
| Addressing, MACs, default routes, ip addr, ip link, ip route and ip neigh | Verified | Report pp. 2–3 and [VM1](phase-2/evidence/network/BSCS25040-web.txt) / [VM2](phase-2/evidence/network/BSCS25040-api.txt) command exports |
| Both guests ping each other and resolve the API on VM1 | Verified | Report p. 4, [forward](phase-2/evidence/network/web-ping.png), [reverse](phase-2/evidence/network/api-ping.png), [resolution](phase-2/evidence/network/web-resolution.png) |
| sudo ss -tulnp on both VMs | Verified | Report p. 5, [web](phase-2/evidence/deployment/web-listeners.png) and [API](phase-2/evidence/deployment/api-listeners.png) |
| Browser through VM1, login, form, records | Verified | Report p. 6, [actual browser requests](phase-2/evidence/deployment/browser.txt) |
| Health via VM1 gives VM2 hostname and database true | Verified | [Windows curl](phase-2/evidence/deployment/final-smoke.txt), report p. 7 |
| Backend peer .10 and forwarded laptop .1 | Verified | [Backend journal](phase-2/evidence/deployment/backend-log.txt), report p. 7 |
| PostgreSQL and backend return automatically after reboot | Verified | [Changed boot IDs and matching database row](phase-2/evidence/deployment/browser.txt), [active services](phase-2/evidence/deployment/api-after-reboot.txt) |
| Q1 subnet, Q2 lookup order, Q3 bind choices, Q4 TCP peer, Q5 browser origin | Addressed | [Report p. 8](phase-2/NetResilience-Phase-2.pdf#page=8). [Live NSS order](phase-2/evidence/deployment/final-smoke.txt) |
| Hostname visible in the prompt of every screenshot | **Partial** | All VM console captures show hostnames. The new browser images show VM1 URLs. The filled form and saved list lack address bars. Browser captures omit the shell prompt. For full prompt evidence, capture the browser and VM terminal together. |

</details>

## Phase 1 historical notes

The original stage notes and partner-laptop socket checklist below refer to Phase 1. The Phase 2 VM tests are recorded separately.

## Stage 1 — Project structure

Set up folders for the backend, the course socket exercise, the TCP/UDP experiments, and tests. The README now links to this log. Git ignores both `.env` and `backend/.env`.

The Python launcher listed Python 3.14.3. PostgreSQL 18 was installed with its service stopped. The course requires Python 3.12 for Stage 2 and PostgreSQL 16 for Stage 6.

## Stage 2 — Python dependencies and environment

Installed Python 3.12.10 and created a project-local virtual environment. Pinned the nine direct backend dependencies in `backend/requirements.txt`. The README includes setup commands for the second laptop. Each laptop uses its own private `.env`; the shared template contains placeholders.

All nine packages imported successfully. The virtual environment satisfied the requirements file and `pip check` found no broken requirements. A configuration check verified the loopback database URL, an HS256 sign/verify round trip, and a Fernet encrypt/decrypt round trip. PostgreSQL connectivity will be tested in Stage 6.

## Stage 3 — TCP socket server

Run `python sockets/server.py` for loopback or `python sockets/server.py --host 0.0.0.0` for LAN testing. The server listens on port 9000, logs the client's IPv4 address and port, and replies LOCAL or REMOTE after receiving data. Press Ctrl+C to stop it.

Short socket checks on the server laptop received LOCAL twice over loopback and twice via its Wi-Fi address. For both bind modes the server continued accepting connections after a client disconnected without sending data. The official four-trial table, partner-laptop observations and established-connection capture are pending Stage 5.

## Stage 4 — TCP socket client

With the server running, open a second PowerShell window in the repository and run `python sockets/client.py 127.0.0.1`. The client sends a greeting to port 9000 and prints the server's reply. For LAN use, pass the server laptop's Wi-Fi IPv4 address instead.

On this laptop the client received LOCAL over both loopback and the Wi-Fi address. With the server stopped, the loopback attempt reported a refused connection and exited with code 1. A separate local test listener confirmed the client could read a reply split across two writes and reject empty or oversized replies. The two-laptop trials and the netstat capture are scheduled for Stage 5.

## Stage 5 — Socket connection tests

Ran trials 1 and 3 with the course server and client at commit `6f28e28`. Both clients printed `LOCAL`. In trial 1 the client was paused just before sending the greeting so Windows could show the established connection. After the capture the client resumed and received the server's reply. The two rows below are the server and client views of that one connection.

```text
TCP    127.0.0.1:9000         127.0.0.1:51623        ESTABLISHED
TCP    127.0.0.1:51623        127.0.0.1:9000         ESTABLISHED
```

Local Stage 5 work is complete. The team deferred trials 2 and 4 to final Phase 1 verification because the partner laptop was unavailable. Once it is available, capture the client error for trial 2 and the server and client output for trial 4. During the same session, verify remote `/api/v1/whoami` on port 8000 and confirm that PostgreSQL port 5432 is unreachable over the LAN once those services are ready.

## Stage 6 — PostgreSQL connection

Installed PostgreSQL 16.16 from the EDB Windows binaries in a user-local directory. The `netresilience` role and database use the credentials from the private `.env`. The connection check passed while PostgreSQL was running, failed after stopping it, and passed after restarting it. The server listens only at `127.0.0.1:5432`.

Windows showed the established connection while SQLAlchemy held it open:

```text
TCP    127.0.0.1:5432         127.0.0.1:52370        ESTABLISHED
TCP    127.0.0.1:52370        127.0.0.1:5432         ESTABLISHED
```

This installation starts manually. After a reboot, start it from PowerShell:

```powershell
$pgRoot = Join-Path $env:LOCALAPPDATA 'NetResilience\postgresql-16'
& "$pgRoot\pgsql\bin\pg_ctl.exe" -D "$pgRoot\data" -l "$pgRoot\postgres.log" -w start
```

The partner-laptop check for port 5432 is deferred to final verification. The HTTP health response can be captured once the API is running.

## Stage 7 — Database models

Created the users and experiment profiles tables. Profiles reference their owner and include an optional binary column for the encrypted contact phone. Table creation ran twice successfully. A live database check wrote and read a user and profile, verified the default user role, and confirmed that duplicate emails, a bad role, a missing owner, and invalid experiment settings are rejected. The test transaction was rolled back.

## Stage 8 — FastAPI application

Ran FastAPI through Uvicorn on port 8000 with proxy headers disabled so the application uses the TCP peer address. API responses use an `ok` flag and either `data` or `error`. Invalid fields, unknown fields and missing query parameters returned HTTP 400. A record query with PostgreSQL stopped returned a JSON HTTP 500 response.

## Stage 9 — Health and whoami

Health returned HTTP 200 with `database: true` while PostgreSQL was running, `false` after stopping it, then `true` after restarting it. Whoami returned `local` over both loopback and the laptop's own Wi-Fi address. The partner-laptop request remains deferred to final verification.

## Stage 10 — Experiment profile CRUD

The `/api/v1/records` routes list, create, read, replace and delete profiles in PostgreSQL. During local development, callers supply an existing user's ID in the `owner_id` query parameter. The routes accept requests over loopback only until JWT authentication can supply the owner. Use disposable development data until then.

Live HTTP checks returned 201 for create and 200 for list, read, replace and delete. A direct PostgreSQL query confirmed the replacement persisted. The API returned 404 for the deleted profile and for a lookup under the other test owner. A request via the laptop's Wi-Fi address returned 403. Temporary users and records were cleaned up after testing.

## Stage 11 — Registration and password hashing

`POST /api/v1/auth/register` normalizes email, hashes the password with bcrypt, and creates a user with the default role. Live checks verified bcrypt against the stored hash and confirmed that duplicate email, a supplied role and a password exceeding bcrypt's byte limit each return 400.

## Stage 12 — JWT authentication

Login sets an HttpOnly, SameSite=Strict cookie scoped to `/api/v1`, with a 20-minute HS256 JWT. `COOKIE_SECURE=false` allows Phase 1 HTTP. Login, logout, change password and `/auth/me` all passed over HTTP. Expired and tampered JWTs returned 401. Changing a password invalidates previous tokens and clears the cookie. Logout clears the browser cookie. A saved copy of the token remains valid until expiry or a password change.

## Stage 13 — Role and ownership checks

Middleware verifies the JWT and reads the current role from PostgreSQL. `GET /api/v1/admin/status` returned 401 while signed out, 403 as a normal user and 200 after promoting a disposable test account in the database. Profile routes derive ownership from the signed-in user. A second user could neither read, update nor delete the first user's profile, and attempting to supply another owner's ID in the query had no effect. The test rows were removed after verification.

## Stage 14 — Sensitive field encryption

Profiles accept an optional `contact_phone`. The API encrypts it into `contact_phone_encrypted` with the Fernet key from the local `.env`. Authorized responses return the decrypted value and use `Cache-Control: no-store`. A full replacement clears the contact phone when the field is omitted or set to null. Keep the same key for existing records so they remain readable.

Live checks compared PostgreSQL ciphertext with the synthetic phone returned by the API. The profile owner could add, read, change and clear the phone. Another user received 404 and a signed-out request received 401. Profiles without a phone remained readable. Invalid ciphertext produced a controlled 500. Test records and accounts were removed after verification.

## Stage 15 — TCP performance measurement

The standalone sender and receiver use TCP port 9001. The sender times a one-byte echo for application RTT, sends the requested payload, and reports goodput from the confirmed byte count and transfer time. The transfer time includes the receiver's confirmation. The receiver defaults to loopback and the sender accepts payloads from 1 byte to 64 MiB.

The receiver confirmed transfers of 1, 1,048,576, 2,097,161 and 67,108,864 bytes. The 1 MiB loopback run measured 0.135 ms application RTT and 11,747.105 Mbit/s payload goodput. These values describe a same-machine run through the local TCP stack. The sender rejected invalid sizes and reported a stopped receiver, and the receiver continued serving after an invalid probe.

## Stage 16 — UDP performance measurement

The standalone sender sends numbered UDP probes to port 9002 and matches each reply to the current probe. It reports application RTT and missed replies using a 250 ms deadline. A real loopback run received all 20 replies with 0.145 ms mean RTT. A controlled local test delayed the first reply past its deadline and received the other three, producing 25% round-trip loss. The sender rejected out-of-range counts and payload sizes.

## Stage 17 — Final local verification

Re-ran the same-laptop course socket trials and both standalone measurement tools. The API smoke test ran against PostgreSQL 16 and verified health, whoami, registration, login, logout, password change, bcrypt storage, HS256 cookie settings, role checks, complete profile CRUD, owner isolation, and Fernet ciphertext at rest. The database reported a loopback-only bind. Disposable API test rows were cleaned up. Earlier entries record the live database outage and established TCP captures.

When the partner laptop is available, record socket trials 2 and 4, remote whoami over port 8000, and the failed LAN connection to PostgreSQL port 5432. For submission, gather the actual response and database evidence listed below, answer the five networking questions, and confirm both partners' commits in the shared repository.

## Phase 1 requirements and evidence

Source: the six-page ITU Phase 1 manual, *Backend, Database & Sockets*. Stage numbers refer to the team's development plan.

| Stage | Implementation or check | Evidence to collect |
| --- | --- | --- |
| 1–2 | Use one shared Git repository, ignore `.env`, and configure Python 3.12. Both partners contribute their own work during the project. | Git history from both partners by phase completion. Stage 1 has no required screenshot. |
| 3–5 | Use standard Python TCP sockets on port 9000. The client sends a message and prints the reply. The server prints the accepted peer IP and port and replies LOCAL for loopback or its own IP, REMOTE otherwise. | Record the four trials below. While a client is connected, capture `netstat -an` showing ESTABLISHED and both endpoints. |
| 6–7 | Use PostgreSQL 16 on IPv4 loopback only, port 5432. Load `DATABASE_URL` from `.env`. Access records through SQLAlchemy ORM with psycopg2-binary. Avoid string-built SQL. | With the backend connected, capture the loopback TCP connection in netstat. From the partner laptop test the server LAN IP on 5432 and record the failed connection. |
| 8–10 | Run FastAPI with Uvicorn on 0.0.0.0:8000. Use versioned routes, GET, POST, PUT or PATCH, DELETE, consistent JSON, and Pydantic validation returning 400 for invalid input. Persist experiment profiles as form records. The manual illustrates `/api/v1/records`. | Capture actual 200, 201, 400, 401, 403, 404 and 500 responses with `curl.exe -v` and matching backend logs as the routes become available. |
| 9 | GET `/api/v1/health` returns hostname, an environment-configured IP, and a database reachability boolean. GET `/api/v1/whoami` uses `request.client.host` and returns client IP, server IP and local or remote. | Capture health with PostgreSQL running and again after stopping it. Capture whoami from this PC over loopback and from the partner PC over LAN. |
| 11–13 | Support registration, POST `/api/v1/auth/login` with email and password, logout, change password, and `/api/v1/auth/me` with user and role. Hash passwords with bcrypt. Verify PyJWT HS256 signature and 15–30 minute expiry on each protected request. Check user/admin roles in middleware. | Capture login cookie flags with verbose curl and decode the JWT header and claims. Explain what the signature protects and why claims can be read. Check an admin route logged out (401), as a user (403), and as an admin. |
| 12–14 | Deliver the JWT in an HttpOnly, SameSite=Strict cookie. Use `COOKIE_SECURE=false` for Phase 1 HTTP and enable Secure with HTTPS. Load the JWT secret, Fernet key and DB credentials with python-dotenv. Encrypt a sensitive form field, for example a profile contact phone, and decrypt it in the authorized API response. | Compare a test user's stored bcrypt hash and the corresponding form record's ciphertext with the authorized API output. Use synthetic contact details. |
| 15–17 | Build and verify standalone TCP/UDP measurements as a NetResilience extension. Finish the official checks using curl or FastAPI's docs. | Keep actual measurements and complete any pending manual evidence. The manual places Nginx rate-limit and firewall-versus-HTTP comparisons in Phase 3. |

## Socket trials

Use both laptops on the same Wi-Fi or hotspot. Record actual server and client output, peer addresses and results in a filled test table. In trial 2, the client supplies the refusal evidence because the server never accepts that connection. If trial 4 fails, check the inbound firewall rule for TCP 9000.

| Trial | Server bind | Client location and destination | Expected | Observed |
| --- | --- | --- | --- | --- |
| 1 | 127.0.0.1 | Server laptop to 127.0.0.1 | LOCAL | Server logged `Reply to 127.0.0.1:51623: LOCAL`. Client printed `LOCAL`. |
| 2 | 127.0.0.1 | Partner laptop to server LAN IP | Connection refused | Deferred to final verification |
| 3 | 0.0.0.0 | Server laptop to its own LAN IP | LOCAL | Server logged `Reply to 192.168.100.8:51624: LOCAL`. Client printed `LOCAL`. |
| 4 | 0.0.0.0 | Partner laptop to server LAN IP | REMOTE | Deferred to final verification |

## Questions for the team's report

Use the collected evidence to explain sockets and the TCP four-tuple, listening and accepted sockets, the peer addresses in trials 1 and 3, the bind addresses and refusal in trial 2, and why the database accepts only loopback connections.
