# Containerized BGP NetDevOps CI/CD Lab
 
[![NetDevOps BGP CI Testbed](https://github.com/KelvinNjiru/NetDevOps-CICD-Testbed/actions/workflows/bgp-ci.yml/badge.svg)](https://github.com/KelvinNjiru/NetDevOps-CICD-Testbed/actions)
 
---
 
## 1. Project Overview & Motivation
This repository is a hands-on learning testbed built to explore **Network Automation and NetDevOps** practices. 
 
Instead of configuring routing devices by hand through a manual CLI or heavy GUI simulators, this project applies Infrastructure as Code (IaC) principles. It automates router configuration generation, containerized topology orchestration, and automated session checks through a CI pipeline.
 
### Core Objectives
* **Data-Driven Configuration:** Decouple environment-specific parameters (ASNs, interfaces, neighbor IPs) from raw syntax using YAML and Jinja2 templates.
* **Programmatic Deployment:** Execute Python scripts to dynamically assemble and inject router configurations into active Linux containers.
* **Automated Network Validation:** Use GitHub Actions to spin up the topology, and check that the BGP session reaches Established on pushes and pull requests to `main`.
 
---
 
## 2. Lab Architecture & Technologies
* **Routing Engine:** FRRouting (FRR running bgpd and zebra)
* **Virtualization & Environment:** Docker, Docker Compose, Linux virtual network namespaces
* **Automation & Scripting:** Python 3, Jinja2, PyYAML
* **Networking Protocols:** Border Gateway Protocol (eBGP between AS 65001 and AS 65002), TCP/IP (Port 179), ICMP (manual testing)
* **Continuous Integration:** GitHub Actions
 
---
 
## 3. Directory Layout
 
* `.github/workflows/bgp-ci.yml` — Automated CI testing workflow
* [`NetDevOps-CI-CD-Documentation.pdf`](NetDevOps-CI-CD-Documentation.pdf) — Complete reference PDF
* `topo.clab.yml` — Containerlab topology definition (not used by CI)
* `data.yml` — Lab variables (ASNs, interfaces, neighbors)
* `template.j2` — Jinja2 template for FRR BGP configuration
* `deploy.py` — Python automation script
* `docker-compose.yml` — Multi-router container definitions
* `.gitignore` — Files excluded from git
* `README.md` — Lab overview and runbook
 
---
 
## 4. Testbed Runbook & Commands
 
### Step 1: Launch Container Topology
Start the two FRR router instances (r1 and r2) on an isolated Docker bridge network (10.0.0.0/24):
 
```bash
docker compose up -d
```
 
### Step 2: Initialize Routing Daemons
Enable `bgpd`, create the CLI configuration files and start the daemons:
 
```bash
docker exec -i r1 sed -i 's/bgpd=no/bgpd=yes/' /etc/frr/daemons
docker exec -i r2 sed -i 's/bgpd=no/bgpd=yes/' /etc/frr/daemons
docker exec -i r1 touch /etc/frr/vtysh.conf
docker exec -i r2 touch /etc/frr/vtysh.conf
docker exec -d r1 /usr/lib/frr/bgpd -d
docker exec -d r2 /usr/lib/frr/bgpd -d
```
 
### Step 3: Run Configuration Automation
Create a virtual environment, install the dependencies and run the deployment script:
 
```bash
python3 -m venv venv
source venv/bin/activate
pip install jinja2 pyyaml
python deploy.py
```
 
### Step 4: Inject a Test Prefix on Router 1 (manual)
Create a dummy interface on r1 to simulate a local subnet, then advertise it:
 
```bash
docker exec r1 ip link add dummy0 type dummy
docker exec r1 ip addr add 192.168.10.1/24 dev dummy0
docker exec r1 ip link set dummy0 up
docker exec r1 vtysh -c "configure terminal" -c "router bgp 65001" \
  -c "address-family ipv4 unicast" -c "network 192.168.10.0/24"
```
 
---
 
## 5. Manual Verification
 
### 1. Check BGP Control Plane Session
Verify that the eBGP session between r1 (10.0.0.10) and r2 (10.0.0.20) reaches the Established state:
 
`docker exec -it r1 vtysh -c "show ip bgp summary"`
 
### 2. Verify Route Table Convergence
Verify that r2 has learned the 192.168.10.0/24 network via BGP next-hop 10.0.0.10:
 
`docker exec -it r2 vtysh -c "show ip route bgp"`
 
### 3. Test End-to-End Data Plane Reachability
Send ICMP echo requests from r2 across the transit link to the simulated LAN interface on r1:
 
`docker exec -it r2 ping -c 3 192.168.10.1`
 
---
 
## 6. Continuous Integration Workflow
The GitHub Actions workflow (`.github/workflows/bgp-ci.yml`) runs on pushes and pull requests to `main`:
 
* Starts the two routers with Docker Compose on an Ubuntu runner.
* Runs `deploy.py` to generate and apply the configuration.
* Fails unless r1's BGP session reaches `Established` (up to 30 attempts, 2 seconds apart).
* On failure, prints the BGP summary and container logs.
 
Route advertisement and ping reachability are manual steps and are not tested in CI.
 
---
 
## 7. Troubleshooting: BGP Session Stays Idle
**Test:** On a test branch, I set r1's `peer_as` to 65999 (r2 uses 65002).
 
**Result:** CI failed after 30 attempts, with the session still `Idle`.
 
**Diagnosis:** `show ip bgp summary` showed r1 expecting neighbor AS 65999, which does not match r2's AS in `data.yml`. The container logs did not explain the failure.
 
**Fix:** `peer_as` for r1 must be 65002. The test branch was not merged.
 
 
