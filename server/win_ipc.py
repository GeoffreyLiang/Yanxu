"""Authenticated local RPC over private Windows named pipes. Never unpickle messages."""

import contextlib
import hashlib
import json
import secrets
import threading
import time
from multiprocessing import AuthenticationError
from multiprocessing.connection import Client, Listener
from pathlib import Path
from .rules import Problem, serial
from .t3_bridge import Offline


def endpoint(path):
    return (
        r"\\.\pipe\Yanxu-"
        + hashlib.sha256(str(path).casefold().encode()).hexdigest()[:30]
    )


def key(path):
    return path.with_suffix(".key").read_bytes()


def request(path, data):
    path = Path(path)
    with Client(endpoint(path), family="AF_PIPE", authkey=key(path)) as channel:
        channel.send_bytes(serial(data).encode())
        if not channel.poll(150):
            raise TimeoutError("本机管道超时")
        return json.loads(channel.recv_bytes(8 << 20))


@contextlib.contextmanager
def pipe(path, callback):
    """A stalled connection must not block the service or other agent sessions."""
    from multiprocessing.connection import deliver_challenge, answer_challenge

    path = Path(path)
    proof = path.with_suffix(".key")
    if not proof.exists():
        with proof.open("xb") as stream:
            stream.write(secrets.token_bytes(32))
    shared = key(path)
    stop = threading.Event()
    slots = threading.BoundedSemaphore(32)

    def serve(conn):
        try:
            with conn:
                if stop.is_set():
                    return
                deliver_challenge(conn, shared)
                answer_challenge(conn, shared)
                if not conn.poll(10):
                    return
                try:
                    data = json.loads(conn.recv_bytes(2 << 20))
                    reply = callback(data)
                except Problem as e:
                    reply = {"error": e.message, "code": e.code}
                except Offline:
                    reply = {"error": "T3 未连接"}
                except (
                    OSError,
                    TypeError,
                    KeyError,
                    ValueError,
                    AttributeError,
                    IndexError,
                ):
                    reply = {"error": "请求格式或文件无效"}
                conn.send_bytes(serial(reply).encode())
        except (EOFError, OSError, ValueError, PermissionError, AuthenticationError):
            pass
        finally:
            slots.release()

    def listen(server):
        while not stop.is_set():
            try:
                conn = server.accept()
                if not slots.acquire(False):
                    conn.close()
                    continue
                threading.Thread(target=serve, args=(conn,), daemon=True).start()
            except (OSError, EOFError):
                if stop.is_set():
                    return
                time.sleep(0.05)

    with Listener(endpoint(path), family="AF_PIPE") as server:
        thread = threading.Thread(target=listen, args=(server,), daemon=True)
        thread.start()
        try:
            yield
        finally:
            stop.set()
            with contextlib.suppress(OSError, EOFError):
                with Client(endpoint(path), family="AF_PIPE"):
                    pass
            thread.join(2)


@contextlib.contextmanager
def gateway(hub):
    from .t3_socket import execute

    with pipe(
        hub.store.root / "state/research.pipe",
        lambda data: dict(data=execute(hub, data)),
    ):
        yield
