"""Persistent MCP transports fail fast: a closed output stays closed, and a dead proxy socket is an error."""
from __future__ import annotations

import socket
import sys
import time

import pytest

from freehand import mcp


def test_a_transport_that_closed_its_output_keeps_reporting_it():
    transport = mcp.Stdio({"command": sys.executable, "args": ["-c", "import os,time; os.close(1); time.sleep(15)"]})
    try:
        with pytest.raises(mcp.McpError, match="closed.*output"):
            transport.receive(1)
        start = time.monotonic()
        with pytest.raises(mcp.McpError, match="closed.*output"):
            transport.receive(5)
        assert time.monotonic() - start < 2
        assert transport.proc.poll() is None
    finally:
        transport.proc.terminate()
        transport.close()


def test_a_silent_proxy_socket_times_out_into_an_mcp_error():
    if not hasattr(socket, "AF_UNIX"):
        pytest.skip("Unix sockets required")
    path = mcp._socket_path("silent", {"command": "fake"})
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        path.unlink(missing_ok=True)
        listener.bind(str(path))
        listener.listen(1)
        with pytest.raises(mcp.McpError, match="no answer from the server"):
            mcp._sock_call(path, {"op": "ping"}, timeout=0.5)
    finally:
        listener.close()
        path.unlink(missing_ok=True)


def test_a_missing_proxy_socket_is_an_mcp_error():
    if not hasattr(socket, "AF_UNIX"):
        pytest.skip("Unix sockets required")
    path = mcp._socket_path("absent", {"command": "fake"})
    with pytest.raises(mcp.McpError, match="could not reach the persistent MCP proxy"):
        mcp._sock_call(path, {"op": "ping"}, timeout=0.5)
