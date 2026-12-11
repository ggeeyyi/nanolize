# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""For Claude Code only: the one way out of a sandbox whose session has no network of its own.

A session reaches its model through the network, so the adapters' sandbox leaves the network
open unless the settings say ``"network": "model"`` (_claude_session.load). With it the sandbox
has a network of its own that holds nothing but its loopback (bubblewrap's --unshare-net, as a
check's sandbox has it), and what leaves it goes through two small programs:

  inside   FORWARD, the first program of the sandbox. It listens on a port of the sandbox's
           loopback, names that port as the session's proxy (HTTPS_PROXY and the like), starts
           the command line in its own place and passes every connection, byte for byte, to a
           socket file that the sandbox shows for reading only.
  outside  a Gate in the adapter, which listens on that socket file. It takes one kind of
           request, CONNECT host:port, and opens the connection only to a host it was given:
           the model's service and what the settings' ``reach`` lists. Every other request is
           refused (403), and the requests are written to the call's record (network.jsonl; no
           more than LINES of them, and the number of the rest).

What is encrypted stays so from the command line to the service: neither program reads what
passes. The account's login is renewed by the adapter, outside the sandbox (_claude_login), so
a session needs no other host for it.

What this closes is a session's connections to other hosts. What it does not:
  - The Gate lets a name through, not what is then said to it. Whoever a session reaches at the
    model's service is reached: another account of that service too, with a key the session
    brought. And where the named host stands behind an address that serves other names as well,
    what is encrypted may name one of those.
  - Socket files that the sandbox shows are doors of their own: a proxy, a database or an agent
    of the machine's that listens on one outside the directories every sandbox covers
    (confinement.kept_back). The machine's resolver is covered here where it listens on one
    (LOOKUPS). Its name cache (nscd) is not: on many machines it is also what answers who a user
    is, and a session without it differs from a check (seen where users are looked up through
    NIS: ``id`` fails, and ``ls -l`` and ``curl`` complain on their standard error). So a name
    that a session's program has it look up still tells the one who answers what was asked: a
    session can pass a little to anyone who runs a name server. ``hide`` covers the directory
    for an owner who would rather have that.
  - A session that shares the machine's processes is not held at all, so none is started
    (_claude_session: a sandbox that cannot make a process namespace is refused the setting).
The command line's own reports to other hosts than the model's (its telemetry) are refused like
everything else.
"""
from __future__ import annotations

import base64
import contextlib
import ipaddress
import json
import os
import re
import select
import socket
import threading
import time
import urllib.parse
from pathlib import Path

MODEL = "api.anthropic.com:443"  # the model's service, where the session's environment names no other
BASE = "ANTHROPIC_BASE_URL"      # in a session's environment: another address of the model's service
# In a session's environment: the model is reached through another provider, whose hosts only the owner knows.
ELSEWHERE = ("CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")
PROXIES = ("HTTPS_PROXY", "https_proxy")  # in the adapter's environment: the machine's own way out, which a Gate takes
# How the name of a variable that names a proxy ends, in either case (HTTPS_PROXY, no_proxy, ftp_proxy,
# npm_config_proxy). FORWARD writes the session's own; the machine's, which may hold a login and which a
# network of the sandbox's own does not reach, are not in what such a session is started with
# (_claude_session.environment).
PROXY = "_proxy"
# Where a machine's resolvers listen: a sandbox that reaches its model's service alone gets a directory there
# that holds the files of the real one and none of its sockets, so that no program of the session has a host's
# name looked up outside through them (the Gate looks up its own). Not the name cache's directory (/run/nscd):
# see the module's text.
LOOKUPS = ("/run/systemd/resolve", "/run/avahi-daemon")
SOCKET = "network.sock"  # in the directory of a call's Gate: the socket file
RECORD = "network.jsonl"  # beside a session's events: one line for every request
HEAD = 16384   # bytes of a request's head
WAIT = 30      # seconds for a request's head, for a connection outwards and for a proxy's answer
LOOK = 0.5     # seconds between two looks at whether the Gate is to rest
NAMED = 200    # characters of what a request named that are written down
LONGEST = 100  # bytes of a socket file's path that the system takes (108 with what ends it; some are left)
MOST = 256     # connections a Gate carries at once; one more is answered with 503
LINES = 20000  # requests a call's record holds; of what follows only the number is written
_HOST = re.compile(r"(?=.{1,253}:)[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?:[0-9]{1,5}\Z")

# The program inside the sandbox: python -I -c FORWARD SOCKET -- COMMAND...
# It runs before the session and with the session's standard streams, so it prints nothing and
# gives them to the command line untouched; the part that stays (a child of the command line)
# holds none of them, and ends with the command line.
FORWARD = r'''
import os, select, signal, socket, sys, threading, time
path, command = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
server = socket.socket()
server.bind(("127.0.0.1", 0))
server.listen(64)
port, started = server.getsockname()[1], os.getpid()
if os.fork():
    server.close()
    for name in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        os.environ[name] = "http://127.0.0.1:%d" % port
    for name in ("NO_PROXY", "no_proxy"):  # what a session's own programs serve and ask on its loopback stays there
        os.environ[name] = "localhost,127.0.0.1,::1"
    for name in ("ALL_PROXY", "all_proxy"):
        os.environ.pop(name, None)
    # The command line starts as it would without this program before it: with the two signals an
    # interpreter ignores for itself as they were, and without the locale an interpreter names for itself.
    try:
        with open("/proc/self/environ", "rb") as stream:
            given = [item[9:] for item in stream.read().split(b"\0") if item.startswith(b"LC_CTYPE=")]
        if given:
            os.environb[b"LC_CTYPE"] = given[0]
        else:
            os.environ.pop("LC_CTYPE", None)
    except OSError:
        pass
    for name in ("SIGPIPE", "SIGXFSZ"):
        signal.signal(getattr(signal, name), signal.SIG_DFL)
    try:
        os.execvp(command[0], command)
    except OSError as error:
        sys.stderr.write("%s: %s\n" % (type(error).__name__, error))
        os._exit(127)
null = os.open(os.devnull, os.O_RDWR)
for descriptor in (0, 1, 2):
    os.dup2(null, descriptor)
try:
    import ctypes
    system = ctypes.CDLL(None)
    system.prctl(1, signal.SIGKILL, 0, 0, 0)  # PR_SET_PDEATHSIG: gone with the command line
    system.prctl(15, b"nanolize-way", 0, 0, 0)  # PR_SET_NAME: not the name of an interpreter, which a session may end
except (ImportError, OSError, AttributeError):
    pass
try:
    os.chdir(os.path.dirname(path) or ".")  # the socket file by its name: its path may be longer than the system takes
except OSError:
    os._exit(1)
name = os.path.basename(path)
def carry(one, other):
    ends = {one.fileno(): (one, other), other.fileno(): (other, one)}
    watch = select.poll()
    for number in ends:
        watch.register(number, select.POLLIN)
    heard = time.monotonic()
    try:
        # Until both sides have ended; a side that is left alone is carried for as long as it says something.
        while ends and os.getppid() == started and (len(ends) == 2 or time.monotonic() - heard < 30):
            for number, _ in watch.poll(2000):
                source, sink = ends[number]
                data = source.recv(65536)
                heard = time.monotonic()
                if data:
                    sink.sendall(data)
                else:  # this side sends no more: said to the other, whose rest is still carried
                    watch.unregister(number)
                    del ends[number]
                    sink.shutdown(socket.SHUT_WR)
    except OSError:
        pass
    finally:
        for each in (one, other):
            try:
                each.close()
            except OSError:
                pass
server.settimeout(2)
while os.getppid() == started:
    try:
        taken, _ = server.accept()
    except socket.timeout:
        continue
    except OSError:  # no descriptor to be had for a moment: the next one is waited for
        time.sleep(0.2)
        continue
    out = None
    try:
        out = socket.socket(socket.AF_UNIX)
        out.connect(name)
        threading.Thread(target=carry, args=(taken, out), daemon=True).start()
    except (OSError, RuntimeError):
        taken.close()
        if out is not None:
            out.close()
os._exit(0)
'''


def host(text):
    """``text`` as a Gate compares it (host:port, the host in lower case), or None when it is no
    host name or address with a port."""
    if not isinstance(text, str) or not _HOST.match(text):
        return None
    name, _, port = text.rpartition(":")
    return name.lower() + ":" + str(int(port)) if 0 < int(port) < 65536 else None


def of_address(address):
    """The host:port of a service's address (https://host[:port]/...), or None: for an address that
    is not https too, which is all that a session's proxy carries."""
    try:
        parts = urllib.parse.urlsplit(address)
        port = parts.port or 443
    except ValueError:
        return None
    return host("%s:%s" % (parts.hostname, port)) if parts.scheme == "https" and parts.hostname else None


def _here(named):
    """Whether host:port names the machine itself: what a sandbox with a network of its own does not
    reach under that name, because the name is its own loopback there."""
    name = named.rpartition(":")[0]
    try:
        address = ipaddress.ip_address(name)
    except ValueError:
        return name == "localhost" or name.endswith(".localhost")
    return address.is_loopback or address.is_unspecified


def allowed(reach, environment):
    """What a session with ``environment`` reaches: the model's service (the address the environment
    names, else MODEL) and the hosts of ``reach``. Raises ValueError, with the words for the owner,
    where the model's service cannot be told or could not be reached: a provider whose hosts the
    adapter does not know while ``reach`` names none; an address that names no host over https, or
    names the machine itself. The address is not repeated in those words: it may hold a login."""
    hosts = []
    if any(environment.get(name, "").strip().lower() not in ("", "0", "false", "no", "off") for name in ELSEWHERE):
        if not reach:
            raise ValueError('the model is reached through another provider (' + ", ".join(
                name for name in ELSEWHERE if environment.get(name)) + '), whose hosts the adapter does not know: '
                'list them in "reach" (host:port), or leave the network open')
    elif environment.get(BASE):
        named = of_address(environment[BASE])
        if named is None:
            raise ValueError(BASE + " names no host a session could be let through to: it must be an https:// "
                             "address with a host name or an address (and a port, where it is not 443)")
        if _here(named):
            raise ValueError(BASE + " names this machine itself (" + named + "), which a sandbox with a network of "
                             "its own does not reach under that name; leave the network open for it")
        hosts.append(named)
    else:
        hosts.append(MODEL)
    return list(dict.fromkeys([*hosts, *reach]))


def upstream(environment):
    """The machine's own proxy for what goes out, from the adapter's ``environment``: (host, port,
    the header that logs in or None), or None without one. Raises ValueError for one a Gate cannot
    go through (anything but a plain http:// proxy). Everything a Gate lets out goes through it:
    what the environment excepts from its proxy (NO_PROXY) is not looked at."""
    address = next((environment[name] for name in PROXIES if environment.get(name)), None)
    if not address:
        return None
    try:
        parts = urllib.parse.urlsplit(address if "://" in address else "http://" + address)
        port = parts.port or 80
    except ValueError:
        parts, port = None, None
    if parts is None or parts.scheme != "http" or not parts.hostname:
        raise ValueError("the machine's proxy (" + PROXIES[0] + ") is none a session can be let out through: "
                         "only a plain http:// proxy is")
    login = None
    if parts.username is not None:
        pair = urllib.parse.unquote(parts.username) + ":" + urllib.parse.unquote(parts.password or "")
        login = "Proxy-Authorization: Basic " + base64.b64encode(pair.encode()).decode()
    return parts.hostname, port, login


class Gate:
    """The way out of one call's sandboxes: a socket file that answers CONNECT for ``hosts`` alone.

    open() makes the socket file, before a session is started: a connection waits there until
    the Gate serves. serve() and rest() go around each session of the call (the adapter forks
    its sessions' keeper with no second thread running: _claude_session.run), and close() ends
    it. ``through`` is the machine's own proxy (upstream) or None."""

    def __init__(self, path, hosts, through=None):
        self.path, self.hosts, self.through = Path(path), frozenset(hosts), through
        self.listener, self.thread, self.resting = None, None, threading.Event()
        self.record, self.lock, self.live, self.workers = None, threading.Lock(), set(), []
        self.written, self.unwritten = 0, 0  # lines of the call's record, and requests that got none

    def open(self):
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            with contextlib.suppress(FileNotFoundError):
                self.path.unlink()
            # The file is made with the socket's own mode: the account's alone from the start, and no path is
            # changed afterwards, which a link could lead elsewhere.
            os.fchmod(listener.fileno(), 0o600)
            place = str(self.path)
            if len(os.fsencode(place)) > LONGEST:
                # A path longer than the system takes for a socket file: by the directory's descriptor instead.
                directory = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    listener.bind("/proc/self/fd/%d/%s" % (directory, self.path.name))
                finally:
                    os.close(directory)
            else:
                listener.bind(place)
            listener.listen(64)
        except OSError:
            listener.close()
            raise
        self.listener = listener

    def forget(self):
        """In a process forked from the adapter: its copy of the listening socket, without the file."""
        if self.listener is not None:
            with contextlib.suppress(OSError):
                self.listener.close()
            self.listener = None

    def serve(self, record=None):
        """Answer requests from now on, in a thread; ``record`` is the file each is written to."""
        if self.listener is None or self.thread is not None:
            return
        self.record = record
        self.resting.clear()
        self.thread = threading.Thread(target=self._accept, daemon=True)
        self.thread.start()

    def rest(self):
        """Stop answering and end every connection: no thread of the Gate is left running. What still
        waits at the socket file was asked by a session that is over, and is not answered in the
        next one's name."""
        if self.thread is None:
            return
        self.resting.set()
        self.thread.join(WAIT)
        with self.lock:
            live, workers = list(self.live), list(self.workers)
        for one in live:
            with contextlib.suppress(OSError):
                one.shutdown(socket.SHUT_RDWR)
        for worker in workers:
            worker.join(WAIT)
        with self.lock:
            self.workers = [worker for worker in self.workers if worker.is_alive()]
            unwritten, self.unwritten = self.unwritten, 0
        if self.listener is not None:
            with contextlib.suppress(OSError):  # until nothing waits any more
                self.listener.settimeout(0)
                while True:
                    self.listener.accept()[0].close()
        if unwritten:
            self._write({"at": round(time.time(), 3), "unwritten": unwritten})
        self.thread = None

    def close(self):
        self.rest()
        if self.listener is not None:
            with contextlib.suppress(OSError):
                self.listener.close()
            self.listener = None
            with contextlib.suppress(OSError):
                self.path.unlink()

    def _accept(self):
        self.listener.settimeout(LOOK)
        while not self.resting.is_set():
            try:
                connection, _ = self.listener.accept()
            except socket.timeout:
                continue
            except OSError:  # no descriptor to be had for a moment: the next one is waited for
                self.resting.wait(LOOK)
                continue
            worker = threading.Thread(target=self._answer, args=(connection,), daemon=True)
            with self.lock:
                self.workers = [one for one in self.workers if one.is_alive()]
                full = len(self.workers) >= MOST
                if not full:
                    self.live.add(connection)
                    self.workers.append(worker)
            try:
                if full:
                    self._note("(not read)", False, "more than %d connections at once" % MOST)
                    connection.settimeout(LOOK)
                    with contextlib.suppress(OSError):  # what was asked is taken first: an answer to a
                        connection.recv(HEAD)           # connection that is ended unread does not arrive
                    connection.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                    connection.close()
                else:
                    worker.start()
            except (OSError, RuntimeError):  # RuntimeError: no thread to be had for a moment
                with self.lock:
                    self.live.discard(connection)
                    if worker in self.workers:
                        self.workers.remove(worker)
                with contextlib.suppress(OSError):
                    connection.close()

    def _write(self, entry, record=None):
        record = record or self.record
        if record is None:
            return
        with contextlib.suppress(OSError):
            descriptor = os.open(record, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(descriptor, (json.dumps(entry) + "\n").encode())
            finally:
                os.close(descriptor)

    def _note(self, named, let, why=None, record=None):
        """One line of the call's record: in ``record``, the file of the session that asked."""
        with self.lock:
            record = record or self.record
            if record is None:
                return
            if self.written >= LINES:
                self.unwritten += 1
                return
            self.written += 1
            self._write({"at": round(time.time(), 3), "to": named, "let": let, **({"why": why} if why else {})}, record)

    def _answer(self, connection):
        outwards, record = None, self.record
        try:
            until, head = time.monotonic() + WAIT, b""
            while b"\r\n\r\n" not in head and len(head) < HEAD:
                left = until - time.monotonic()  # for the whole head, not for each part
                if left <= 0:
                    return
                connection.settimeout(left)
                part = connection.recv(4096)
                if not part:
                    return
                head += part
            head, ended, rest = head.partition(b"\r\n\r\n")
            first = head.split(b"\r\n", 1)[0].decode("latin-1").split()
            named = host(first[1]) if len(first) == 3 and first[0].upper() == "CONNECT" else None
            said = " ".join(first[:2])[:NAMED] if named is None else named
            if not ended:
                self._note(said, False, "a head of more than %d bytes" % HEAD, record)
                connection.settimeout(LOOK)
                with contextlib.suppress(OSError):  # what still comes is taken first, as far as it goes: an
                    for _ in range(16):             # answer to a connection that is ended unread does not arrive
                        if not connection.recv(HEAD):
                            break
                connection.settimeout(WAIT)
                connection.sendall(b"HTTP/1.1 431 Request Header Fields Too Large\r\nContent-Length: 0\r\n"
                                   b"Connection: close\r\n\r\n")
                return
            connection.settimeout(WAIT)
            if named is None or named not in self.hosts:
                self._note(said, False, None if named else "no CONNECT host:port", record)
                connection.sendall(_refusal(said))
                return
            try:
                outwards, more = self._reach(named)
            except (OSError, ValueError) as error:
                self._note(named, False, type(error).__name__ + ": " + str(error)[:NAMED], record)
                connection.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                return
            self._note(named, True, None, record)
            connection.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n" + more)
            if rest:
                outwards.sendall(rest)
            _pass(connection, outwards, self.resting)
        except (OSError, ValueError):
            pass
        finally:
            for one in (connection, outwards):
                if one is not None:
                    with contextlib.suppress(OSError):
                        one.close()
                    with self.lock:
                        self.live.discard(one)

    def _connect(self, name, port):
        """A connection to ``name``, with one deadline for all of its addresses, of which each gets its
        share: an address that answers nothing does not take the time of the next. It is among the
        Gate's connections while it is made, so that a Gate that is to rest ends the attempt."""
        until, failed = time.monotonic() + WAIT, None
        addresses = socket.getaddrinfo(name, port, type=socket.SOCK_STREAM)
        for index, (family, kind, protocol, _, address) in enumerate(addresses):
            left = until - time.monotonic()
            if left <= 0 or self.resting.is_set():
                break
            one = None
            try:
                one = socket.socket(family, kind, protocol)
                with self.lock:
                    self.live.add(one)
                one.settimeout(left / (len(addresses) - index))
                one.connect(address)
                return one
            except OSError as error:
                failed = error
                if one is not None:
                    with self.lock:
                        self.live.discard(one)
                    one.close()
        raise failed or TimeoutError("no address of " + name + " was reached in time")

    def _reach(self, named):
        """A connection to ``named``, opened here or through the machine's own proxy, and what the proxy
        sent after its answer's head (bytes of the host's, which the session is to get)."""
        name, _, port = named.rpartition(":")
        if self.through is None:
            return self._connect(name, int(port)), b""
        proxy, at, login = self.through
        outwards = self._connect(proxy, at)
        try:
            outwards.sendall(("CONNECT %s HTTP/1.1\r\nHost: %s\r\n%s\r\n" % (
                named, named, login + "\r\n" if login else "")).encode("latin-1"))
            until, answer = time.monotonic() + WAIT, b""
            while b"\r\n\r\n" not in answer and len(answer) < HEAD:
                left = until - time.monotonic()
                if left <= 0:
                    break
                outwards.settimeout(left)
                part = outwards.recv(4096)
                if not part:
                    break
                answer += part
            head, ended, more = answer.partition(b"\r\n\r\n")
            status = head.split(b"\r\n", 1)[0].split()
            if not ended or len(status) < 2 or status[1] != b"200":
                raise ValueError("the machine's proxy answered " + head.split(b"\r\n", 1)[0].decode("latin-1")[:80])
        except BaseException:
            with self.lock:
                self.live.discard(outwards)
            outwards.close()
            raise
        return outwards, more


def _refusal(named):
    body = ("nanolize: this session's sandbox reaches its model's service only (network: model); "
            + named + " is not let through.\n").encode("latin-1", "replace")
    return (b"HTTP/1.1 403 Forbidden\r\nContent-Type: text/plain\r\nContent-Length: " + str(len(body)).encode()
            + b"\r\nConnection: close\r\n\r\n" + body)


def _pass(one, other, resting):
    """Bytes both ways between two connections until both have ended, or until the Gate is to rest.
    A side that sends no more is said to the other, whose rest is still carried for as long as it
    says something: a side that is left alone and silent for WAIT seconds is ended."""
    ends = {one.fileno(): (one, other), other.fileno(): (other, one)}
    watch = select.poll()
    for number, (source, _) in ends.items():
        source.settimeout(None)
        watch.register(number, select.POLLIN)
    heard = time.monotonic()
    while ends and not resting.is_set() and (len(ends) == 2 or time.monotonic() - heard < WAIT):
        for number, _ in watch.poll(LOOK * 1000):
            source, sink = ends[number]
            data = source.recv(65536)
            heard = time.monotonic()  # an end is heard too: the other side has WAIT seconds from it
            if data:
                sink.sendall(data)
            else:
                watch.unregister(number)
                del ends[number]
                sink.shutdown(socket.SHUT_WR)
