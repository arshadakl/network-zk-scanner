import argparse
import asyncio
import ipaddress
import socket
from contextlib import suppress
from zk import ZK, const

# 1) find local IP (best-effort)
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # doesn't actually connect; just picks a local IP
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

# 2) create a host list (assume /24 by default)
def hosts_from_local_ip(local_ip, prefix=24):
    network = ipaddress.ip_network(f"{local_ip}/{prefix}", strict=False)
    return [str(h) for h in network.hosts()]

# 3) async probe for TCP port (4370)
async def probe_port(host, port=3000, timeout=1.0):
    try:
        conn = asyncio.open_connection(host, port)
        reader, writer = await asyncio.wait_for(conn, timeout)
        writer.close()
        with suppress(Exception):
            await writer.wait_closed()
        return True
    except Exception:
        return False

async def scan_hosts(hosts, ports=[80, 443], concurrency=200):
    """Scan hosts for multiple ports and return dict of {ip: [open_ports]}"""
    sem = asyncio.Semaphore(concurrency)
    results = {}

    async def worker(h, port):
        async with sem:
            if await probe_port(h, port):
                if h not in results:
                    results[h] = []
                results[h].append(port)

    # Create tasks for all host+port combinations
    tasks = [worker(h, p) for h in hosts for p in ports]
    await asyncio.gather(*tasks)
    return results

# 4) get serial number from ZK device (async version)
async def get_serial_number_async(ip, port=4370, timeout=10):
    """Async wrapper for ZK serial number retrieval"""
    loop = asyncio.get_event_loop()
    try:
        # Run blocking ZK operations in thread pool to avoid blocking event loop
        def _get_serial():
            zk = ZK(ip, port=port, timeout=timeout)
            zk.connect()
            try:
                return zk.get_serialnumber()
            finally:
                zk.disconnect()
        
        serial = await loop.run_in_executor(None, _get_serial)
        return {"ip": ip, "serial": serial, "status": "success"}
    except Exception as e:
        return {"ip": ip, "serial": None, "status": "error", "error": str(e)}

def parse_ports(port_string):
    """Parse comma-separated port string into list of integers"""
    try:
        return [int(p.strip()) for p in port_string.split(',')]
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid port format: {port_string}. Use comma-separated numbers like 80,443")

async def main(ports_to_scan):
    local_ip = get_local_ip()
    print("Local IP:", local_ip)
    hosts = hosts_from_local_ip(local_ip, prefix=24)  # change prefix if needed
    
    print(f"Scanning {len(hosts)} hosts for ports {ports_to_scan}...")
    
    found = await scan_hosts(hosts, ports=ports_to_scan)
    
    print(f"\n✓ Found {len(found)} device(s) with open ports:")
    print("="*60)
    for ip, open_ports in sorted(found.items()):
        ports_str = ", ".join(str(p) for p in sorted(open_ports))
        print(f"  {ip}: ports {ports_str}")
    print("="*60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scan local network for open ports")
    parser.add_argument("-p", "--ports", type=parse_ports, default=[80, 443],
                        help="Comma-separated list of ports to scan (default: 80,443)")
    args = parser.parse_args()
    
    asyncio.run(main(args.ports))