#!/usr/bin/env python3
"""Self-contained smoke test. Leaves no wallet or block data behind."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import time


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def free_loopback_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class LocalRegtest:
    def __init__(self, daemon, cli, datadir):
        self.daemon, self.cli, self.datadir = daemon, cli, str(datadir)
        self.port = free_loopback_port()
        self.proc = None

    def rpc(self, *args):
        return subprocess.check_output(
            [self.cli, "-regtest", "-datadir=" + self.datadir,
             "-rpcconnect=127.0.0.1", f"-rpcport={self.port}",
             "-rpcclienttimeout=5", *args],
            text=True, stderr=subprocess.PIPE, timeout=12).strip()

    def read(self, *args):
        return json.loads(self.rpc(*args))

    def start(self):
        require(self.proc is None, "A test node is already running")
        self.proc = subprocess.Popen(
            [self.daemon, "-regtest", "-datadir=" + self.datadir,
             f"-rpcport={self.port}", "-rpcbind=127.0.0.1",
             "-rpcallowip=127.0.0.1", "-listen=0", "-connect=0",
             "-dnsseed=0", "-discover=0", "-networkactive=0",
             "-persistmempool=0", "-printtoconsole=0"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.monotonic() + 20
        while time.monotonic() < end:
            require(self.proc.poll() is None, "Test node exited before ready")
            if (Path(self.datadir) / "regtest" / ".cookie").is_file():
                try:
                    self.rpc("getblockcount")
                    return
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                    pass
            time.sleep(0.2)
        raise RuntimeError("Test node did not become ready")

    def stop(self):
        if self.proc is None:
            return
        proc = self.proc
        try:
            if proc.poll() is None:
                self.rpc("stop")
                proc.wait(timeout=20)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
            self.proc = None
        require(proc.returncode == 0, "Test node did not shut down cleanly")

    def verify_no_peers(self):
        net = self.read("getnetworkinfo")
        require(net["networkactive"] is False and net["connections"] == 0,
                "Regtest networking was not disabled")


def check(daemon, cli, datadir):
    n = LocalRegtest(daemon, cli, datadir)
    try:
        n.start()
        n.verify_no_peers()
        n.rpc("-named", "createwallet", "wallet_name=review_only", "load_on_startup=true")
        dest = n.rpc("-rpcwallet=review_only", "getnewaddress")
        require(dest.startswith("bcrt1"), "Unexpected network address type")
        require(len(n.read("generatetoaddress", "101", dest)) == 101,
                "The exact local test block count was not generated")
        chain = n.read("getblockchaininfo")
        bal = n.read("-rpcwallet=review_only", "getbalances")
        require(chain["chain"] == "regtest" and chain["blocks"] == 101,
                "Unexpected network or height")
        require(bal["mine"]["trusted"] == 50 and bal["mine"]["immature"] == 5000,
                "Unexpected regtest reward maturity")
        n.stop()
        n.start()
        n.verify_no_peers()
        after = n.read("getblockchaininfo")
        require(after["chain"] == "regtest" and after["blocks"] == 101 and
                chain["bestblockhash"] == after["bestblockhash"],
                "Chain changed after restart")
        require(n.read("-rpcwallet=review_only", "getbalances") == bal,
                "Wallet totals changed after restart")
        require(n.read("verifychain", "4", "101") is True, "Local chain verification failed")
        n.stop()
        return {"scope": "upstream Bitcoin Core regtest; synthetic, no public network",
                "tests": {"network_isolated_before_and_after": True,
                          "fresh_regtest_and_101_blocks": True,
                          "reward_maturity": True, "restart_chain_identity": True,
                          "restart_wallet_consistency": True, "verifychain": True},
                "production_claims": False}
    finally:
        if n.proc is not None:
            try:
                n.stop()
            except (RuntimeError, subprocess.SubprocessError):
                pass


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bitcoind", required=True, type=lambda p: str(Path(p).resolve(strict=True)))
    p.add_argument("--bitcoin-cli", required=True, type=lambda p: str(Path(p).resolve(strict=True)))
    a = p.parse_args()
    with tempfile.TemporaryDirectory(prefix="hanbyul-review-") as data:
        print(json.dumps(check(a.bitcoind, a.bitcoin_cli, data), indent=2))


if __name__ == "__main__":
    main()
