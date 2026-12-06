"""Thin OSC helpers over python-osc: a multi-destination sender and a sample-and-hold receiver.

Not imported inside TouchDesigner (TD uses its own OSC In/Out DATs).
"""
from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass

import numpy as np
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer
from pythonosc.udp_client import SimpleUDPClient

from .schema import Schema, Stream


class Sender:
    """Send the same message to several destinations. Never raises on network errors."""

    def __init__(self, destinations: list[tuple[str, int]]):
        self.clients = [SimpleUDPClient(h, int(p)) for h, p in destinations]

    def send(self, address: str, args) -> None:
        if isinstance(args, np.ndarray):
            args = [float(x) for x in args.ravel()]
        for c in self.clients:
            try:
                c.send_message(address, args)
            except OSError:
                pass

    def announce(self, schema: Schema, names=None) -> None:
        for s in schema.streams.values():
            if names is None or s.name in names:
                self.send(f"/sl/meta/{s.name}", s.meta_args())


@dataclass
class Held:
    value: np.ndarray
    t: float


class Receiver:
    """Background OSC server. Vector streams are validated and sample-and-held; text and control
    messages go to queues that the owner drains on its own clock."""

    def __init__(self, schema: Schema, host: str, port: int):
        self.schema = schema
        self.lock = threading.Lock()
        self.held: dict[tuple[str, int], Held] = {}
        self.text: queue.Queue = queue.Queue()
        self.ctrl: queue.Queue = queue.Queue()
        self.rejected = 0
        d = Dispatcher()
        d.set_default_handler(self._on_message)
        self.server = BlockingOSCUDPServer((host, int(port)), d)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self) -> "Receiver":
        self.thread.start()
        return self

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def _on_message(self, address: str, *args) -> None:
        if address.startswith("/sl/ctrl/"):
            self.ctrl.put((address[len("/sl/ctrl/"):], list(args)))
            return
        stream, idx = self.schema.resolve(address)
        if stream is None:
            return
        if stream.kind == "text":
            self.text.put((stream.name, list(args), time.monotonic()))
            return
        v = self.schema.coerce(stream, args)
        if v is None:
            self.rejected += 1
            return
        with self.lock:
            self.held[(stream.name, idx)] = Held(v, time.monotonic())

    def get(self, stream: Stream, idx: int = 0, now: float | None = None) -> tuple[np.ndarray, bool]:
        """Latest value and whether it is fresh. Stale or missing inputs read as zeros."""
        now = time.monotonic() if now is None else now
        with self.lock:
            h = self.held.get((stream.name, idx))
        if h is None or now - h.t > self.schema.stale_after:
            return stream.zeros(), False
        return h.value, True

    def drain(self, q: queue.Queue) -> list:
        out = []
        while True:
            try:
                out.append(q.get_nowait())
            except queue.Empty:
                return out
