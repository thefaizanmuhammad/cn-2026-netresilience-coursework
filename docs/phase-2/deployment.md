# NetResilience deployment

The Windows browser opens **http://192.168.40.10**. Only VM1 serves the frontend. VM1 resolves api.lab.local to VM2 from /etc/hosts. PostgreSQL and the Python application share VM2.

Both VirtualBox 7.2.24 guests run Ubuntu Server 24.04.5 LTS. Each has one vCPU, a 16 GiB dynamically allocated VDI, one NAT adapter and one host-only adapter. VM1 has 768 MiB of RAM and VM2 has 1024 MiB.

## Addressing

| Machine | Host-only IP | Host-only MAC | NAT MAC |
| --- | --- | --- | --- |
| Windows host | 192.168.40.1/24 | 0a:00:27:00:00:38 | n/a |
| BSCS25040-web | 192.168.40.10/24 | 08:00:27:4b:73:3f | 08:00:27:1b:1a:94 |
| BSCS25040-api | 192.168.40.20/24 | 08:00:27:89:3e:f9 | 08:00:27:b3:34:66 |

The lab network is 192.168.40.0/24 (mask 255.255.255.0). Both guests reach peers directly via enp0s8. No gateway or DHCP is configured on that link. The disabled VirtualBox DHCP server still lists its inactive default 192.168.56.x pool. Each separate NAT adapter gets 10.0.2.15/24 on enp0s3 and a default route via 10.0.2.2. Use the private addresses for SSH.

Adapt the Netplan files for [web](../../deployment/netplan/BSCS25040-web.yaml) and [api](../../deployment/netplan/BSCS25040-api.yaml) to your own interface names and MAC addresses.

## Reproduce with fresh guests

1. Check host routes for overlap with 192.168.40.0/24. In VirtualBox Network Manager create a host-only adapter with 192.168.40.1 and mask 255.255.255.0. Disable only its DHCP server.
2. Use the Ubuntu Server 24.04 installer or a prepared server image. Create two independent disks, assign the resources above and attach adapter 1 to NAT and adapter 2 to that host-only network. Enable OpenSSH and authorize your own public key. The original lab used NoCloud provisioning. The guest images, seed media and private key are outside the repository.
3. At each guest console run `ip -br link`, `ip route` and `sudo netplan get`. Match both NIC MACs to VirtualBox. Adapt the corresponding YAML to those MACs. Keep DHCP on NAT and only a static /24 on the private link. Back up the existing configuration outside /etc/netplan before editing its owning file. Avoid duplicate definitions or replacing unrelated interfaces. Use the console to run `sudo netplan generate` and `sudo netplan try`, then confirm once both routes work.
4. Use `sudo hostnamectl set-hostname BSCS25040-web` on VM1 and `sudo hostnamectl set-hostname BSCS25040-api` on VM2. Check each local hostname entry in /etc/hosts. On VM1 add `192.168.40.20 api.lab.local` once. Repeat the connectivity checks below.
5. Before accepting SSH keys on a replacement VM, compare the fingerprint shown by SSH to `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` on its console. Use your own SSH paths and account for the commands below.

## Connect from PowerShell

Keep the private key and the seed images outside Git. The ubuntu account has passwordless sudo. SSH requires a key. Keep the local lab folder in place because the VMs reference the seed ISOs.

```powershell
$lab = "$env:LOCALAPPDATA\NetResilience\phase-2"
$vb = Join-Path $env:ProgramFiles 'Oracle\VirtualBox\VBoxManage.exe'
& $vb list runningvms
# If stopped, start only the machines that are off.
# & $vb startvm BSCS25040-web --type headless
# & $vb startvm BSCS25040-api --type headless
$options = @('-i', "$lab\lab_ed25519", '-o', "UserKnownHostsFile=$lab\known_hosts", '-o', 'StrictHostKeyChecking=yes')
ssh.exe @options ubuntu@192.168.40.10
# Exit the first session before connecting to VM2.
ssh.exe @options ubuntu@192.168.40.20
```

## Check connectivity

Windows commands produced the [host-only configuration](evidence/network/host-only.txt), [adapter assignments](evidence/network/adapters.txt) and [host pings](evidence/network/host-ping.txt). The corresponding [configuration](evidence/network/host-only.png), [adapters](evidence/network/adapters.png) and [ping](evidence/network/host-ping.png) screenshots show those Windows exports displayed on VM1. All other screenshots show live guest commands captured from VirtualBox consoles.

```powershell
& $vb list hostonlyifs
& $vb list dhcpservers
& $vb showvminfo BSCS25040-web
& $vb showvminfo BSCS25040-api
ping.exe -n 3 192.168.40.10
ping.exe -n 3 192.168.40.20
```

| Checks | VM1 | VM2 |
| --- | --- | --- |
| Hostname, OS, addresses | [web](evidence/network/web-address.png) | [api](evidence/network/api-address.png) |
| Links, routes, neighbours | [web](evidence/network/web-routes.png) | [api](evidence/network/api-routes.png) |
| Peer ping and route | [web to api](evidence/network/web-ping.png) | [api to web](evidence/network/api-ping.png) |
| Netplan, NAT HTTPS, SSH | [web](evidence/network/web-netplan.png) | [api](evidence/network/api-netplan.png) |
| Command logs | [web](evidence/network/BSCS25040-web.txt) | [api](evidence/network/BSCS25040-api.txt) |

Run on both guests.

```bash
hostname
ip addr
ip link
ip route
ip neigh
sudo netplan get
systemctl is-active ssh
curl -4fsS -o /dev/null -w "HTTP %{http_code}\n" https://archive.ubuntu.com/ubuntu/dists/noble/InRelease
```

On VM1, /etc/hosts contains `192.168.40.20 api.lab.local`. [Resolution evidence](evidence/network/web-resolution.png)

```bash
ping -c 3 192.168.40.20
cat /etc/hosts
getent hosts api.lab.local
ping -c 3 api.lab.local
```

On VM2, run `ping -c 3 192.168.40.10`. All final ping samples returned 3/3 replies.

## Prepare the Windows session

Run from the repository root in PowerShell 7. The SSH host keys must already have been verified during VM setup. Never upload the Windows .env, virtual environment, private key or development database. The commands use the lab's key location and ubuntu account. On a fresh pair of VMs use your own key and verified known_hosts file and change the SSH username if needed.

```powershell
$lab = "$env:LOCALAPPDATA\NetResilience\phase-2"
$opt = @('-i', "$lab\lab_ed25519", '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', "UserKnownHostsFile=$lab\known_hosts")
$a = 'ubuntu@192.168.40.20'
$w = 'ubuntu@192.168.40.10'
$PSNativeCommandUseErrorActionPreference = $true
$ErrorActionPreference = 'Stop'
```

## VM2 | API and database

These setup commands target a dedicated lab machine. They restart its PostgreSQL cluster. Verify the target first. The deployed dependency versions are recorded in [the Linux lock file](../../deployment/requirements-linux.lock). The first installation used [the direct requirements](../../deployment/requirements.txt) and pip freeze to generate the lock.

```powershell
ssh.exe @opt $a 'hostname; free -m; df -h /; python3.12 --version'
ssh.exe @opt $a 'sudo apt-get update && sudo apt-get install -y --no-install-recommends postgresql-16 python3.12-venv'
ssh.exe @opt $a 'mkdir -p nr-stage/backend/app nr-stage/deployment'
scp.exe @opt backend/app/*.py "${a}:nr-stage/backend/app/"
scp.exe @opt backend/requirements.txt "${a}:nr-stage/backend/"
scp.exe @opt -r deployment/api-setup.sh deployment/requirements.txt deployment/requirements-linux.lock deployment/worker.py deployment/postgresql deployment/systemd "${a}:nr-stage/deployment/"
ssh.exe @opt $a 'set -e; cd nr-stage; sudo install -d /opt/netresilience; sudo cp -r backend deployment /opt/netresilience/; cd /opt/netresilience; sudo chown -R root:root backend deployment; sudo chmod -R a+rX backend deployment; sudo sed -i "s/\r$//" deployment/api-setup.sh deployment/postgresql/*.conf deployment/systemd/*.service'
ssh.exe @opt $a 'set -e; cd /opt/netresilience; sudo python3.12 -m venv venv; sudo venv/bin/python -m pip install --only-binary=:all: -r deployment/requirements-linux.lock; venv/bin/python -m pip check; sudo bash deployment/api-setup.sh'
ssh.exe @opt $a 'systemctl is-active postgresql postgresql@16-main netresilience; sudo ss -tulnp; sudo journalctl -u netresilience -b -n 12 --no-pager'
ssh.exe @opt $w 'getent hosts api.lab.local; curl -fsS http://api.lab.local:8000/api/v1/health'
```

The [setup script](../../deployment/api-setup.sh) preserves the original HBA file and places the [app rules](../../deployment/postgresql/pg_hba.lab.conf) first. Local socket logins by the app role are rejected. Only its own database at 127.0.0.1/32 accepts SCRAM authentication. [PostgreSQL settings](../../deployment/postgresql/lab.conf) bind to localhost.

The [bootstrap](../../deployment/postgresql/bootstrap.py) generates new secrets directly on VM2. The root-owned /etc/netresilience/api.env is mode 0600. Preserve this file securely with database backups, especially the Fernet key needed to decrypt existing contacts. The [service](../../deployment/systemd/netresilience.service) passes the environment to the unprivileged netresilience account. The setup runs backend.app.database and backend.app.models with this account. COOKIE_SECURE is false for the lab's plain HTTP connection.

One [Uvicorn worker](../../deployment/worker.py) runs under Gunicorn. Its proxy header rewriting is disabled. The API response identifies the network peer. Only for a connection from VM1 does the application log bounded representations of X-Real-IP and X-Forwarded-For. Nginx overwrites X-Real-IP with its peer address and appends that address to X-Forwarded-For. Earlier entries in that chain can be client-supplied. Neither header authorizes access.

## VM1 | Vue and Nginx

Use the Windows production build. Run npm ci in frontend first if the dependencies are missing. The [site configuration](../../deployment/nginx/lab) retains the entire API path because proxy_pass has no trailing URI. The [setup script](../../deployment/web-setup.sh) disables Ubuntu's default site symlink, tests the configuration and reloads Nginx.

```powershell
npm.cmd --prefix frontend run build
ssh.exe @opt $w 'getent hosts api.lab.local; sudo apt-get update && sudo apt-get install -y --no-install-recommends nginx'
ssh.exe @opt $w 'mkdir -p nr-stage'
scp.exe @opt -r frontend/dist deployment/nginx/lab deployment/web-setup.sh "${w}:nr-stage/"
ssh.exe @opt $w 'set -e; cd nr-stage; sed -i "s/\r$//" web-setup.sh lab; sudo bash web-setup.sh'
ssh.exe @opt $w 'sudo nginx -t; systemctl is-enabled nginx; systemctl is-active nginx; sudo ss -tulnp'
curl.exe -fsS http://192.168.40.10/api/v1/health
curl.exe -fsS http://192.168.40.10/api/v1/whoami
ssh.exe @opt $a 'sudo journalctl -u netresilience -b -g "whoami tcp_peer" -o cat --no-pager'
```

## Repeat the deployment test

The [browser test](../../tests/deployed-flow.cjs) **reboots both lab VMs**. Run only when both are available for interruption. It uses local Chrome and Playwright, signs up a disposable account, verifies one profile directly in PostgreSQL, changes the password, checks both boot IDs, reloads the same browser session and logs out. It deletes records only for the generated account matched by ID and email. It does not print the credentials. If interrupted, review any leftover disposable rows before cleanup.

```powershell
$env:NODE_PATH = Join-Path $env:TEMP 'netresilience-test-tools\node_modules'
node tests/deployed-flow.cjs --reboot
```

Install the test-only Playwright package as shown in [browser tests](../../README.md#browser-tests). The reboot runner is specific to the original Windows lab's SSH key path, account and hostnames. For other installations use the manual checks above, or adjust those test settings first. The default screenshot folder is frontend/.screenshots/deployed.

See the [evidence index](../progress.md#phase-2) for the original VM captures, browser log and reboot results.
