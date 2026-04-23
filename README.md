# network-zk-scanner

A fast async local network scanner for discovering devices with open ports, with built-in support for querying ZKTeco biometric/attendance devices.

## Features

- Auto-detects your local network from the machine's active IP
- Async TCP port scanning with configurable concurrency (default: 200)
- Supports scanning multiple ports in a single run
- ZKTeco device integration — retrieve serial numbers over port 4370
- Windows-friendly `.bat` launcher included

## Requirements

- Python 3.8+
- [`zklib` / `pyzk`](https://github.com/fananimi/pyzk) for ZK device support

Install dependencies:

```bash
pip install pyzk
```

## Usage

### Direct Python

```bash
# Scan default ports (80, 443)
python scan-ip.py

# Scan custom ports
python scan-ip.py -p 80,443,8080,4370
```

### Windows Batch Launcher

```bat
ip-scan.bat
ip-scan.bat -p 4370,80
```

> The batch file uses `%~dp0` to automatically resolve its own directory, so it works from any location without hardcoded paths.

## Arguments

| Flag | Description | Default |
|------|-------------|---------|
| `-p`, `--ports` | Comma-separated list of ports to scan | `80,443` |

## Example Output

```
Local IP: 192.168.1.100
Scanning 254 hosts for ports [80, 443, 4370]...

✓ Found 3 device(s) with open ports:
============================================================
  192.168.1.1:  ports 80, 443
  192.168.1.50: ports 4370
  192.168.1.55: ports 80
============================================================
```

## Project Structure

```
.
├── scan-ip.py      # Main scanner script
├── ip-scan.bat     # Windows batch launcher (uses %~dp0 for portable path)
└── README.md
```

## Notes

- Scanning is limited to `/24` networks (254 hosts) by default. Change the `prefix` value in `main()` to adjust.
- Increase or decrease `concurrency` in `scan_hosts()` depending on your network and system limits.
- ZK serial number retrieval (`get_serial_number_async`) runs blocking I/O in a thread pool to avoid stalling the event loop.

