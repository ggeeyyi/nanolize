# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The way out of a Claude Code session's sandbox that has no network of its own
(nanolize.runners._claude_egress): the gate outside and the program inside, each by itself.

Nothing here leaves this machine: what stands for a host is a server on its loopback. The two
together inside the real bubblewrap are in test_claude_runners.NetworkTests.
"""
import base64
import contextlib
import json
import os
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from nanolize.runners import _claude_egress as egress


def answering(test, proxy=False, early=b""):
    """A server on this machine's loopback, for as long as ``test`` runs: its port. It answers
    ping with pong; as a ``proxy`` it first answers a CONNECT with 200 (and ``early``, bytes of
    the host's that arrive with the answer) and keeps the request's head in the list it also
    returns."""
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(8)
    test.addCleanup(server.close)
    heads = []

    def serve():
        while True:
            try:
                taken, _ = server.accept()
            except OSError:
                return
            with taken:
                try:
                    if proxy:
                        head = b""
                        while b"\r\n\r\n" not in head:
                            part = taken.recv(4096)
                            if not part:
                                break
                            head += part
                        heads.append(head.decode("latin-1"))
                        taken.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n" + early)
                    if taken.recv(16) == b"ping":
                        taken.sendall(b"pong")
                except OSError:
                    pass

    threading.Thread(target=serve, daemon=True).start()
    return (server.getsockname()[1], heads) if proxy else server.getsockname()[1]


def ask(path, first, then=b"ping"):
    """What the gate at the socket file ``path`` answers to the request line ``first``: (the status
    of its answer, what came after the answer's head: all of it for a refusal, else what was
    there already and what came once ``then`` was sent)."""
    with socket.socket(socket.AF_UNIX) as one:
        one.settimeout(20)
        one.connect(str(path))
        head = b""
        with contextlib.suppress(ConnectionError):  # a gate that takes no more ends the connection unread
            one.sendall(first.encode() + b"\r\nHost: x\r\n\r\n")
        with contextlib.suppress(ConnectionError):
            while b"\r\n\r\n" not in head:
                part = one.recv(4096)
                if not part:
                    break
                head += part
        head, _, body = head.partition(b"\r\n\r\n")
        status = head.split(b"\r\n")[0].split()[1].decode() if head else None
        if status != "200":
            with contextlib.suppress(ConnectionError):  # a refusal ends the connection: everything it says
                while True:
                    part = one.recv(4096)
                    if not part:
                        break
                    body += part
            return status, body.decode()
        one.sendall(then)
        return status, (body + one.recv(16)).decode()


def lines(record):
    return [json.loads(line) for line in Path(record).read_text().splitlines()]


class Scene(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.top = Path(temporary.name).resolve()

    def gate(self, hosts, through=None, name="network.sock"):
        gate = egress.Gate(self.top / name, hosts, through)
        gate.open()
        self.addCleanup(gate.close)
        return gate


class GateTests(Scene):
    def test_a_host_of_the_gate_is_reached_and_every_other_request_is_refused_and_written_down(self):
        model, other = answering(self), answering(self)
        gate = self.gate(["127.0.0.1:%d" % model])
        record = self.top / "network.jsonl"
        gate.serve(record)
        self.assertEqual(ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % model), ("200", "pong"))
        status, said = ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % other)
        self.assertEqual((status, said), ("403", "nanolize: this session's sandbox reaches its model's service only "
                                                 "(network: model); 127.0.0.1:%d is not let through.\n" % other))
        self.assertEqual(ask(gate.path, "CONNECT EXAMPLE.com:443 HTTP/1.1")[0], "403")
        # Only a CONNECT with a host and a port is a request: nothing is fetched for a session, and nothing guessed.
        for first in ("GET http://127.0.0.1:%d/ HTTP/1.1" % model, "CONNECT 127.0.0.1 HTTP/1.1",
                      "CONNECT 127.0.0.1:%d" % model, "POST / HTTP/1.1"):
            self.assertEqual(ask(gate.path, first)[0], "403", first)
        gate.rest()
        asked = lines(record)
        self.assertEqual([(entry["to"], entry["let"]) for entry in asked[:3]],
                         [("127.0.0.1:%d" % model, True), ("127.0.0.1:%d" % other, False), ("example.com:443", False)])
        self.assertEqual([(entry["let"], entry.get("why")) for entry in asked[3:]], [(False, "no CONNECT host:port")] * 4)
        self.assertEqual(asked[3]["to"], "GET http://127.0.0.1:%d/" % model)
        self.assertEqual(stat.S_IMODE(record.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(gate.path.stat().st_mode), 0o600)  # made so: the account's alone from the start

    def test_a_head_without_an_end_is_refused_before_anything_is_reached_and_the_gate_goes_on(self):
        model = answering(self)
        gate = self.gate(["127.0.0.1:%d" % model])
        record = self.top / "network.jsonl"
        gate.serve(record)
        with socket.socket(socket.AF_UNIX) as one:
            one.settimeout(20)
            one.connect(str(gate.path))
            # A first line the gate would let through, and then a head that never ends.
            with contextlib.suppress(OSError):  # the gate answers and ends the connection once it has read enough
                one.sendall(b"CONNECT 127.0.0.1:%d HTTP/1.1\r\nX-Filler: " % model + b"x" * (2 * egress.HEAD))
            answer = b""
            with contextlib.suppress(OSError):
                while True:
                    part = one.recv(4096)
                    if not part:
                        break
                    answer += part
        self.assertEqual(answer.split(b"\r\n")[0], b"HTTP/1.1 431 Request Header Fields Too Large")
        self.assertEqual(ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % model), ("200", "pong"))
        gate.rest()
        self.assertEqual([(entry["to"], entry["let"], entry.get("why")) for entry in lines(record)],
                         [("127.0.0.1:%d" % model, False, "a head of more than %d bytes" % egress.HEAD),
                          ("127.0.0.1:%d" % model, True, None)])

    def test_a_side_that_sends_no_more_still_gets_the_others_rest(self):
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        self.addCleanup(server.close)

        def serve():  # reads until the client has said everything, and answers only then
            taken, _ = server.accept()
            with taken:
                said = b""
                while True:
                    part = taken.recv(4096)
                    if not part:
                        break
                    said += part
                taken.sendall(b"heard " + said)

        threading.Thread(target=serve, daemon=True).start()
        gate = self.gate(["127.0.0.1:%d" % server.getsockname()[1]])
        gate.serve()
        with socket.socket(socket.AF_UNIX) as one:
            one.settimeout(20)
            one.connect(str(gate.path))
            one.sendall(b"CONNECT 127.0.0.1:%d HTTP/1.1\r\n\r\n" % server.getsockname()[1])
            self.assertEqual(one.recv(64).split()[1], b"200")
            one.sendall(b"all of it")
            one.shutdown(socket.SHUT_WR)
            self.assertEqual(one.recv(64), b"heard all of it")
            self.assertEqual(one.recv(64), b"")

    def test_a_side_that_is_left_alone_and_silent_is_ended(self):
        # A session's program that ends closes its connection; a host that takes no notice would keep the gate's
        # end of it, and one of the connections the gate carries at once, for as long as the session runs.
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        self.addCleanup(server.close)
        gate = self.gate(["127.0.0.1:%d" % server.getsockname()[1]])
        with mock.patch.object(egress, "WAIT", 1):
            gate.serve()
            before = threading.active_count()
            with socket.socket(socket.AF_UNIX) as one:
                one.settimeout(20)
                one.connect(str(gate.path))
                one.sendall(b"CONNECT 127.0.0.1:%d HTTP/1.1\r\n\r\n" % server.getsockname()[1])
                self.assertEqual(one.recv(64).split()[1], b"200")
            held, _ = server.accept()  # the host: it reads nothing, says nothing and ends nothing
            self.addCleanup(held.close)
            for _ in range(100):
                if threading.active_count() == before:
                    break
                time.sleep(0.1)
            else:
                self.fail("the gate still carries a connection whose one side has ended and whose other is silent")

    def test_a_gate_that_is_to_rest_opens_no_connection(self):
        model = answering(self)
        gate = self.gate(["127.0.0.1:%d" % model])
        gate.resting.set()
        with self.assertRaises(OSError):
            gate._connect("127.0.0.1", model)
        self.assertEqual(gate.live, set())
        gate.resting.clear()
        with gate._connect("127.0.0.1", model) as one:
            self.assertEqual(gate.live, {one})  # among the gate's connections from before it is made

    def test_no_more_connections_are_carried_at_once_than_the_gate_takes_and_no_more_lines_written(self):
        model = answering(self)
        gate = self.gate(["127.0.0.1:%d" % model])
        record = self.top / "network.jsonl"
        with mock.patch.object(egress, "MOST", 1), mock.patch.object(egress, "LINES", 3):
            gate.serve(record)
            with socket.socket(socket.AF_UNIX) as held:
                held.settimeout(20)
                held.connect(str(gate.path))
                held.sendall(b"CONNECT 127.0.0.1:%d HTTP/1.1\r\n\r\n" % model)
                self.assertEqual(held.recv(64).split()[1], b"200")
                self.assertEqual(ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % model)[0], "503")  # one too many
            for _ in range(5):  # the one before has ended: the gate takes the next, once its worker has ended too
                for _ in range(100):
                    status = ask(gate.path, "CONNECT example.com:443 HTTP/1.1")[0]
                    if status == "403":
                        break
                    time.sleep(0.05)
                self.assertEqual(status, "403")
            gate.rest()
        asked = lines(record)
        self.assertEqual(len(asked), 4)  # three requests, and how many more there were
        self.assertEqual((asked[1]["to"], asked[1]["let"], asked[1]["why"]),
                         ("(not read)", False, "more than 1 connections at once"))
        self.assertEqual(set(asked[3]), {"at", "unwritten"})
        self.assertGreaterEqual(asked[3]["unwritten"], 3)

    def test_a_host_that_cannot_be_reached_is_answered_as_such_and_the_gate_goes_on(self):
        closed = socket.socket()
        closed.bind(("127.0.0.1", 0))
        gone = closed.getsockname()[1]
        closed.close()
        model = answering(self)
        gate = self.gate(["127.0.0.1:%d" % gone, "127.0.0.1:%d" % model])
        gate.serve(self.top / "network.jsonl")
        self.assertEqual(ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % gone)[0], "502")
        self.assertEqual(ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % model), ("200", "pong"))
        (first, _) = [json.loads(line) for line in (self.top / "network.jsonl").read_text().splitlines()]
        self.assertEqual((first["let"], first["why"].split(":")[0]), (False, "ConnectionRefusedError"))

    def test_the_gate_answers_between_serve_and_rest_and_leaves_no_thread_behind(self):
        # The adapter forks a process for every session of a call, and never with a second thread running
        # (_claude_session.run): the gate's threads are there only while a session runs.
        model = answering(self)
        before = threading.active_count()
        gate = self.gate(["127.0.0.1:%d" % model])
        self.assertEqual(threading.active_count(), before)  # opened, and nothing runs: a request waits
        waiting = socket.socket(socket.AF_UNIX)
        self.addCleanup(waiting.close)
        waiting.settimeout(20)
        waiting.connect(str(gate.path))
        waiting.sendall(b"CONNECT 127.0.0.1:%d HTTP/1.1\r\n\r\n" % model)
        gate.serve()
        self.assertEqual(waiting.recv(64).split()[1], b"200")  # what was asked before is answered now
        gate.rest()  # with that connection still open
        self.assertEqual(threading.active_count(), before)
        self.assertEqual(waiting.recv(16), b"")
        gate.serve()  # the call's next session
        self.assertEqual(ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % model), ("200", "pong"))
        gate.close()
        self.assertEqual((threading.active_count(), gate.path.exists()), (before, False))

    def test_what_a_session_that_is_over_left_waiting_is_not_answered_in_the_next_ones_name(self):
        model = answering(self)
        gate = self.gate(["127.0.0.1:%d" % model])
        record = self.top / "network.jsonl"
        late = socket.socket(socket.AF_UNIX)
        self.addCleanup(late.close)
        late.settimeout(20)
        late.connect(str(gate.path))
        late.sendall(b"CONNECT 127.0.0.1:%d HTTP/1.1\r\n\r\n" % model)
        # As at the end of a session whose last request the gate had not taken up yet: its thread has ended.
        gate.record, gate.thread = record, threading.Thread(target=lambda: None)
        gate.thread.start()
        gate.rest()
        try:
            self.assertEqual(late.recv(64), b"")
        except ConnectionResetError:
            pass
        gate.serve(record)  # the call's next session
        self.assertEqual(ask(gate.path, "CONNECT 127.0.0.1:%d HTTP/1.1" % model), ("200", "pong"))
        gate.rest()
        self.assertEqual(len(lines(record)), 1)

    def test_a_socket_file_at_a_path_longer_than_the_system_takes_is_made_by_its_directory(self):
        deep = self.top / ("d" * 60) / ("e" * 60)
        deep.mkdir(parents=True)
        gate = egress.Gate(deep / egress.SOCKET, [])
        gate.open()
        self.addCleanup(gate.close)
        self.assertGreater(len(str(gate.path)), 108)
        self.assertTrue(stat.S_ISSOCK(gate.path.stat().st_mode))
        self.assertEqual(stat.S_IMODE(gate.path.stat().st_mode), 0o600)

    def test_what_goes_out_goes_through_the_machines_own_proxy_where_it_has_one(self):
        model = answering(self)
        proxy, heads = answering(self, proxy=True)
        login = "Proxy-Authorization: Basic " + base64.b64encode(b"owner:pass word").decode()
        gate = self.gate(["models.example.com:443"], ("127.0.0.1", proxy, login))
        gate.serve()
        self.assertEqual(ask(gate.path, "CONNECT models.example.com:443 HTTP/1.1"), ("200", "pong"))
        self.assertEqual(heads, ["CONNECT models.example.com:443 HTTP/1.1\r\nHost: models.example.com:443\r\n"
                                 + login + "\r\n\r\n"])
        # What the host sent at once, and the proxy with its answer, is the session's.
        eager, _ = answering(self, proxy=True, early=b"hello ")
        early = self.gate(["models.example.com:443"], ("127.0.0.1", eager, None), name="early.sock")
        early.serve()
        self.assertEqual(ask(early.path, "CONNECT models.example.com:443 HTTP/1.1"), ("200", "hello pong"))
        # A proxy that answers no, or nothing: the request is not let through.
        refusing = self.gate(["models.example.com:443"], ("127.0.0.1", model, None), name="second.sock")
        refusing.serve()
        self.assertEqual(ask(refusing.path, "CONNECT models.example.com:443 HTTP/1.1")[0], "502")


class WordsTests(unittest.TestCase):
    def test_a_host_is_a_name_or_an_address_with_a_port(self):
        self.assertEqual([egress.host(text) for text in ("API.Example.com:443", "10.0.0.7:08443", "localhost:1")],
                         ["api.example.com:443", "10.0.0.7:8443", "localhost:1"])
        for text in ("example.com", "example.com:", ":443", "example.com:0", "example.com:65536", "a b:443",
                     "https://example.com:443", "*.example.com:443", "-x.com:443", "x" * 254 + ":443", None, 443):
            self.assertIsNone(egress.host(text), text)

    def test_the_models_service_is_what_the_environment_names_else_the_one_of_the_command_line(self):
        self.assertEqual(egress.allowed([], {}), ["api.anthropic.com:443"])
        self.assertEqual(egress.allowed(["mirror.example.com:443", "api.anthropic.com:443"], {}),
                         ["api.anthropic.com:443", "mirror.example.com:443"])
        self.assertEqual(egress.allowed([], {"ANTHROPIC_BASE_URL": "https://LLM.internal.example/v1"}),
                         ["llm.internal.example:443"])
        self.assertEqual(egress.allowed([], {"ANTHROPIC_BASE_URL": "https://10.0.0.7:8443"}), ["10.0.0.7:8443"])
        # Only https passes a session's proxy as a CONNECT, and the address may hold a login: it is not repeated.
        for address in ("llm.internal.example", "ftp://llm.internal.example/", "https://:443/", "https://x:port/",
                        "http://llm.internal.example:4000", "https://owner:secret-token@[::1]:8443/v1"):
            with self.assertRaises(ValueError, msg=address) as raised:
                egress.allowed([], {"ANTHROPIC_BASE_URL": address})
            self.assertIn("ANTHROPIC_BASE_URL names no host a session could be let through to", str(raised.exception))
            self.assertNotIn("secret-token", str(raised.exception))
        # The machine itself is not what a sandbox with a network of its own finds under that name.
        for address in ("https://127.0.0.1:4000", "https://localhost/v1", "https://gateway.localhost:8443",
                        "https://127.8.9.1", "https://0.0.0.0:4000"):
            with self.assertRaises(ValueError, msg=address) as raised:
                egress.allowed([], {"ANTHROPIC_BASE_URL": address})
            self.assertIn("ANTHROPIC_BASE_URL names this machine itself", str(raised.exception))
        self.assertEqual(egress.allowed([], {"ANTHROPIC_BASE_URL": "https://127.example.com"}), ["127.example.com:443"])
        # Another provider: its hosts are the owner's to name, and without one no session could reach its model.
        with self.assertRaises(ValueError) as raised:
            egress.allowed([], {"CLAUDE_CODE_USE_VERTEX": "1"})
        self.assertIn("(CLAUDE_CODE_USE_VERTEX), whose hosts the adapter does not know", str(raised.exception))
        self.assertEqual(egress.allowed(["aiplatform.example.com:443"], {"CLAUDE_CODE_USE_VERTEX": "true"}),
                         ["aiplatform.example.com:443"])
        self.assertEqual(egress.allowed([], {"CLAUDE_CODE_USE_BEDROCK": "0"}), ["api.anthropic.com:443"])
        # Another provider's sessions do not go to the address either: it does not stand for their hosts.
        both = {"CLAUDE_CODE_USE_BEDROCK": "1", "ANTHROPIC_BASE_URL": "https://llm.internal.example"}
        self.assertEqual(egress.allowed(["bedrock.example.com:443"], both), ["bedrock.example.com:443"])
        with self.assertRaises(ValueError):
            egress.allowed([], both)

    def test_the_machines_proxy_is_read_from_the_adapters_environment(self):
        self.assertIsNone(egress.upstream({}))
        self.assertIsNone(egress.upstream({"HTTPS_PROXY": ""}))
        self.assertEqual(egress.upstream({"HTTPS_PROXY": "http://proxy.example:3128"}), ("proxy.example", 3128, None))
        self.assertEqual(egress.upstream({"https_proxy": "proxy.example:8080/"}), ("proxy.example", 8080, None))
        self.assertEqual(egress.upstream({"HTTPS_PROXY": "http://owner:pass%20word@proxy.example"}),
                         ("proxy.example", 80, "Proxy-Authorization: Basic " + base64.b64encode(b"owner:pass word").decode()))
        for address in ("https://proxy.example:3128", "socks5://proxy.example:1080", "http://:3128", "http://x:port"):
            with self.assertRaises(ValueError, msg=address):
                egress.upstream({"HTTPS_PROXY": address})


CLIENT = """import os, socket, sys
names = ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy")
assert len({os.environ[name] for name in names}) == 1 and os.environ["NO_PROXY"] == os.environ["no_proxy"] == "localhost,127.0.0.1,::1"
assert "ALL_PROXY" not in os.environ and sys.stdin.read() == "the prompt"
at = int(os.environ["HTTPS_PROXY"].rsplit(":", 1)[1])
one = socket.create_connection(("127.0.0.1", at), timeout=10)
one.sendall(("CONNECT %s HTTP/1.1\\r\\n\\r\\n" % sys.argv[1]).encode())
head = b""
while b"\\r\\n\\r\\n" not in head:
    part = one.recv(4096)
    if not part:
        break
    head += part
print(head.split(b"\\r\\n")[0].split()[1].decode(), flush=True)
if b" 200 " in head.split(b"\\r\\n")[0]:
    one.sendall(b"ping")
    print(one.recv(16).decode(), flush=True)
print(at, flush=True)
sys.exit(7)
"""


class ForwardTests(Scene):
    """The program inside the sandbox, run here without one: it and the gate share this machine's loopback."""

    def run_behind(self, gate, target, **options):
        client = self.top / "client.py"
        client.write_text(CLIENT)
        return subprocess.run([sys.executable, "-I", "-c", egress.FORWARD, str(gate.path), "--", sys.executable, "-I",
                               str(client), target], input="the prompt", capture_output=True, text=True, timeout=60,
                              env={"PATH": os.environ.get("PATH", ""), "ALL_PROXY": "socks5://elsewhere:1", **options})

    def test_the_socket_file_is_reached_at_a_path_longer_than_the_system_takes(self):
        model = answering(self)
        deep = self.top / ("d" * 60) / ("e" * 60)
        deep.mkdir(parents=True)
        gate = egress.Gate(deep / egress.SOCKET, ["127.0.0.1:%d" % model])
        gate.open()
        self.addCleanup(gate.close)
        self.assertGreater(len(str(gate.path)), 108)
        gate.serve()
        done = self.run_behind(gate, "127.0.0.1:%d" % model)
        self.assertEqual((done.returncode, done.stdout.split()[:2], done.stderr), (7, ["200", "pong"], ""))

    def test_the_command_line_starts_with_the_signals_and_the_locale_it_would_have_without_the_program(self):
        # An interpreter ignores two signals for itself and, where no locale is named, names one for itself. A
        # program started in its place would keep both, and so would every command of the session: a pipe's
        # writer would not end with its reader, and a test that reads the locale would see another than a check.
        gate = self.gate([])
        said = "grep SigIgn /proc/self/status; echo \"LC_CTYPE=${LC_CTYPE-unset}\""
        for given in ({}, {"LC_CTYPE": "POSIX"}, {"LC_CTYPE": "en_US.UTF-8"}):
            with self.subTest(given=given):
                environment = {"PATH": os.environ.get("PATH", ""), "LANG": "C", **given}
                plain = subprocess.run(["/bin/sh", "-c", said], capture_output=True, text=True, timeout=60, env=environment)
                behind = subprocess.run([sys.executable, "-I", "-c", egress.FORWARD, str(gate.path), "--", "/bin/sh", "-c",
                                         said], capture_output=True, text=True, timeout=60, env=environment)
                self.assertEqual((behind.returncode, behind.stdout, behind.stderr), (0, plain.stdout, ""))
                ignored = int(plain.stdout.split()[1], 16)
                self.assertEqual(ignored & (1 << (signal.SIGPIPE - 1) | 1 << (signal.SIGXFSZ - 1)), 0)
                self.assertIn("LC_CTYPE=" + given.get("LC_CTYPE", "unset") + "\n", plain.stdout)

    def test_the_command_line_runs_in_the_programs_place_with_its_streams_and_its_connections_reach_the_gate(self):
        model = answering(self)
        gate = self.gate(["127.0.0.1:%d" % model])
        gate.serve()
        started = time.monotonic()
        done = self.run_behind(gate, "127.0.0.1:%d" % model)
        status, answer, port = done.stdout.split()
        # Its standard input, its output and its exit status are the command line's own, and the part that
        # stays behind holds none of them: the call returned when the command line ended.
        self.assertEqual((done.returncode, status, answer, done.stderr), (7, "200", "pong", ""))
        self.assertLess(time.monotonic() - started, 30)
        done = self.run_behind(gate, "example.com:443")
        self.assertEqual((done.returncode, done.stdout.split()[0]), (7, "403"))
        # The part that stayed ends with the command line: nothing listens on its port any more.
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", int(port)), timeout=5).close()
            except ConnectionRefusedError:
                break
            time.sleep(0.1)
        else:
            self.fail("the program still listens after its command line ended")

    def test_a_command_line_that_cannot_be_started_is_said_and_is_exit_status_127(self):
        gate = self.gate([])
        done = subprocess.run([sys.executable, "-I", "-c", egress.FORWARD, str(gate.path), "--", str(self.top / "none")],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 127)
        self.assertIn("FileNotFoundError", done.stderr)


if __name__ == "__main__":
    unittest.main()
