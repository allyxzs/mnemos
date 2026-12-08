"""A small, loopback-only HTTP dashboard for a local Mnemos memory archive."""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import threading
from collections import Counter
from concurrent.futures import TimeoutError as FutureTimeout
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Coroutine
from urllib.parse import parse_qs, urlsplit

from mnemos.core.engine import MnemosEngineV2
from mnemos.core.models import MemoryNode
from mnemos.security.sanitizer import MemoryPoisoningError

MAX_BODY_BYTES = 64 * 1024
REQUEST_TIMEOUT_SECONDS = 30


class _AsyncBridge:
    """Runs the engine's async API on one loop shared by HTTP request threads."""

    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run, name="mnemos-async-loop", daemon=True)
        self.thread.start()

    def _run(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def run(self, coroutine: Coroutine[Any, Any, Any]) -> Any:
        future = asyncio.run_coroutine_threadsafe(coroutine, self.loop)
        try:
            return future.result(timeout=REQUEST_TIMEOUT_SECONDS)
        except FutureTimeout:
            future.cancel()
            raise TimeoutError("A operação excedeu o limite de 30 segundos.") from None

    def close(self) -> None:
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(timeout=2)
        self.loop.close()


def _node_payload(node: MemoryNode) -> dict[str, Any]:
    return {
        "id": node.id,
        "content": node.content,
        "tier": node.tier.value,
        "importance": node.importance,
        "access_count": node.access_count,
        "created_at": node.created_at,
        "last_accessed": node.last_accessed,
        "metadata": node.metadata,
        "content_hash": node.content_hash,
    }


def _stats(engine: MnemosEngineV2) -> dict[str, Any]:
    tiers = Counter(node.tier.value for node in engine._nodes.values())
    edge_count = sum(len(edges) for edges in engine.graph.adj.values())
    return {
        "total_nodes": len(engine._nodes),
        "total_edges": edge_count,
        "tiers": dict(tiers),
        "conflicts": len(engine.graph.conflicts),
        "integrity": engine.ledger.verify_integrity(engine._nodes),
        "state_root": engine.ledger.compute_state_root(),
    }


def create_handler(engine: MnemosEngineV2, bridge: _AsyncBridge) -> type[BaseHTTPRequestHandler]:
    web_root = Path(__file__).with_name("web")

    class MnemosHandler(BaseHTTPRequestHandler):
        server_version = "MnemosLocal/3.0"

        def log_message(self, _format: str, *_args: Any) -> None:
            return

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                "script-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; "
                "base-uri 'none'; frame-ancestors 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _read_json(self) -> dict[str, Any]:
            raw_length = self.headers.get("Content-Length", "0")
            try:
                length = int(raw_length)
            except ValueError:
                raise ValueError("Content-Length inválido.") from None
            if length < 0 or length > MAX_BODY_BYTES:
                raise ValueError("O corpo da requisição excede o limite de 64 KB.")
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ValueError("Envie um objeto JSON válido.") from None
            if not isinstance(payload, dict):
                raise ValueError("O corpo JSON deve ser um objeto.")
            return payload

        def do_GET(self) -> None:  # noqa: N802 - stdlib HTTP handler API
            parsed = urlsplit(self.path)
            if parsed.path == "/":
                self._static("index.html", "text/html; charset=utf-8")
                return
            if parsed.path == "/mark.svg":
                self._static("mark.svg", "image/svg+xml; charset=utf-8")
                return
            if parsed.path in {"/api/v1/health", "/api/v1/stats"}:
                stats = _stats(engine)
                stats["status"] = "ok"
                stats["version"] = "3.0.0"
                self._json(HTTPStatus.OK, stats)
                return
            if parsed.path == "/api/v1/memories":
                query = parse_qs(parsed.query)
                try:
                    limit = max(1, min(100, int(query.get("limit", [40])[0])))
                except ValueError:
                    self._json(HTTPStatus.BAD_REQUEST, {"error": "limit precisa ser um inteiro."})
                    return
                nodes = sorted(
                    engine._nodes.values(), key=lambda node: node.created_at, reverse=True
                )[:limit]
                self._json(HTTPStatus.OK, {"count": len(nodes), "items": [_node_payload(n) for n in nodes]})
                return
            if parsed.path == "/api/v1/export":
                nodes = sorted(engine._nodes.values(), key=lambda node: node.created_at)
                edges = [
                    {
                        "source": edge.source_id,
                        "relation": edge.relation,
                        "target": edge.target_id,
                        "weight": edge.weight,
                        "negated": edge.negated,
                        "evidence_count": len(edge.evidence_hashes),
                    }
                    for bucket in engine.graph.adj.values()
                    for edge in bucket
                ]
                self._json(
                    HTTPStatus.OK,
                    {"format": "mnemos-export-v1", "stats": _stats(engine), "memories": [_node_payload(n) for n in nodes], "relations": edges},
                )
                return
            self._json(HTTPStatus.NOT_FOUND, {"error": "Rota não encontrada."})

        def _static(self, filename: str, content_type: str) -> None:
            try:
                body = (web_root / filename).read_bytes()
            except OSError:
                self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Arquivo do painel ausente."})
                return
            self._send(HTTPStatus.OK, body, content_type)

        def do_POST(self) -> None:  # noqa: N802 - stdlib HTTP handler API
            try:
                payload = self._read_json()
                if self.path == "/api/v1/memories":
                    self._remember(payload)
                elif self.path == "/api/v1/recall":
                    self._recall(payload)
                elif self.path == "/api/v1/audit":
                    report = bridge.run(engine.verify_and_heal())
                    self._json(HTTPStatus.OK, {"report": report})
                else:
                    self._json(HTTPStatus.NOT_FOUND, {"error": "Rota não encontrada."})
            except MemoryPoisoningError as error:
                self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(error)})
            except (ValueError, TypeError) as error:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            except TimeoutError as error:
                self._json(HTTPStatus.GATEWAY_TIMEOUT, {"error": str(error)})
            except Exception:
                self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Não foi possível concluir a operação."})

        def _remember(self, payload: dict[str, Any]) -> None:
            content = payload.get("content")
            if not isinstance(content, str) or not content.strip():
                raise ValueError("O campo content precisa conter uma memória.")
            importance = payload.get("importance", 0.7)
            if isinstance(importance, bool) or not isinstance(importance, (int, float)):
                raise ValueError("importance precisa ser um número entre 0 e 1.")
            if not 0 <= importance <= 1:
                raise ValueError("importance precisa estar entre 0 e 1.")
            triplets = payload.get("triplets", [])
            if not isinstance(triplets, list):
                raise ValueError("triplets precisa ser uma lista de relações.")
            normalized_triplets: list[tuple[str, str, str]] = []
            for triple in triplets:
                if (
                    not isinstance(triple, list)
                    or len(triple) != 3
                    or not all(isinstance(part, str) and part.strip() for part in triple)
                ):
                    raise ValueError("Cada relação precisa conter sujeito, relação e objeto em texto.")
                normalized_triplets.append(tuple(part.strip() for part in triple))
            node = bridge.run(
                engine.remember(
                    content,
                    importance=float(importance),
                    triplets=normalized_triplets,
                    metadata={"origin": "mnemos-observatory"},
                )
            )
            self._json(HTTPStatus.CREATED, {"item": _node_payload(node)})

        def _recall(self, payload: dict[str, Any]) -> None:
            query = payload.get("query")
            if not isinstance(query, str) or not query.strip():
                raise ValueError("O campo query precisa conter uma busca.")
            try:
                top_k = int(payload.get("top_k", 8))
            except (TypeError, ValueError):
                raise ValueError("top_k precisa ser um inteiro entre 1 e 20.") from None
            if not 1 <= top_k <= 20:
                raise ValueError("top_k precisa estar entre 1 e 20.")
            seeds = payload.get("seed_entities", [])
            if not isinstance(seeds, list) or not all(isinstance(item, str) for item in seeds):
                raise ValueError("seed_entities precisa ser uma lista de textos.")
            results = bridge.run(engine.recall(query.strip(), top_k=top_k, seed_entities=seeds))
            hits = [{**_node_payload(node), "score": score} for node, score in results]
            self._json(HTTPStatus.OK, {"query": query, "count": len(hits), "hits": hits})

    return MnemosHandler


def run_dashboard(
    host: str = "127.0.0.1", port: int = 8765, db_path: str | Path | None = None
) -> None:
    """Start the local dashboard; loopback binding is the safe default."""
    if not 0 <= port <= 65535:
        raise ValueError("A porta deve estar entre 0 e 65535.")
    if db_path is None:
        db_path = Path.home() / ".local" / "share" / "mnemos" / "memory.sqlite3"
    database = Path(db_path).expanduser().resolve()
    database.parent.mkdir(parents=True, exist_ok=True)

    key_file = database.with_suffix(database.suffix + ".key")
    if key_file.exists():
        secret_key = key_file.read_text(encoding="utf-8").strip()
        if len(secret_key) < 16:
            raise ValueError(f"Chave de integridade inválida em {key_file}.")
    elif database.exists() and database.stat().st_size:
        # Keep memories written by older releases verifiable on first launch.
        secret_key = "mnemos-v2-sovereign-secret"
        descriptor = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as key_handle:
            key_handle.write(secret_key)
        print("Arquivo anterior detectado; preservando a chave legada de integridade.")
    else:
        secret_key = secrets.token_hex(32)
        descriptor = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as key_handle:
            key_handle.write(secret_key)

    engine = MnemosEngineV2(db_path=database, secret_key=secret_key)
    bridge = _AsyncBridge()
    server = ThreadingHTTPServer((host, port), create_handler(engine, bridge))
    server.daemon_threads = True
    address, bound_port = server.server_address[:2]
    print(f"Mnemos Observatory 3.0 em http://{address}:{bound_port}")
    print(f"Arquivo SQLite: {database}")
    if address not in {"127.0.0.1", "::1", "localhost"}:
        print("Aviso: o painel está acessível fora deste computador; use um proxy autenticado.")
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nMnemos Observatory encerrado.")
    finally:
        server.server_close()
        bridge.close()
