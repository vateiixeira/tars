"""Processos persistentes para os modelos, encerrados no descarregamento e na saída do backend."""

from __future__ import annotations

import multiprocessing
import os
import signal
import threading
import weakref
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool


def _child_start(init: Callable[..., None] | None, *args) -> None:
    """Initializer do filho: ignora Ctrl+C, sai junto com o pai e então roda `init(*args)`.

    O Ctrl+C no terminal manda SIGINT ao grupo de processos inteiro, filho incluído; quem decide o
    desligamento é o pai, e um filho morto ali faria a reunião em finalização perder a separação.
    O backend sai por `os._exit` e pode morrer por `kill -9`; sem a vigia, o filho ficaria órfão
    para sempre esperando trabalho. Ela só roda quando o GIL do filho está livre, então um `process`
    em andamento termina antes (o `terminate_children` do pai mata o filho na hora).
    """
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    parent = multiprocessing.parent_process()
    if parent is not None:

        def exit_with_parent() -> None:
            parent.join()
            os._exit(0)

        threading.Thread(target=exit_with_parent, name="vigia-do-pai", daemon=True).start()
    if init is not None:
        init(*args)


# Referências fracas: um backend largado sem `close()` não segura o pool, e o pool coletado encerra
# o próprio filho (o `concurrent.futures` acorda a thread gerente quando o executor some).
_live_pools: weakref.WeakSet[ProcessPoolExecutor] = weakref.WeakSet()
_live_lock = threading.Lock()


def terminate_children() -> None:
    """Encerra os filhos dos modelos, inclusive durante uma inferência.

    Para a saída do processo: o backend a chama logo antes do `os._exit`, e a saída normal do
    interpretador também. Espera no máximo 1 s pelo lock da lista de pools.
    """
    locked = _live_lock.acquire(timeout=1.0)
    try:
        pools = list(_live_pools)
        _live_pools.clear()
    finally:
        if locked:
            _live_lock.release()
    for pool in pools:
        _shutdown(pool, terminate=True)


def _shutdown(pool: ProcessPoolExecutor, *, terminate: bool) -> None:
    processes = []
    if terminate:
        # Não há API pública para os processos do pool antes do 3.14 (`terminate_workers`); sem o
        # atributo, sobra o encerramento normal abaixo e a vigia do pai no filho.
        processes = list((getattr(pool, "_processes", None) or {}).values())
    pool.shutdown(wait=False, cancel_futures=True)
    for proc in processes:
        proc.terminate()


# Roda antes do `_python_exit` do `concurrent.futures` (registrado depois dele, e a lista roda do
# fim para o começo): sem isso, um `process` em andamento seguraria a saída até terminar.
_register_atexit = getattr(threading, "_register_atexit", None)
if _register_atexit is not None:
    _register_atexit(terminate_children)


class ModelProcessExited(RuntimeError):
    """O processo filho caiu antes de devolver o resultado."""


class ChildProcess:
    """Um processo filho persistente (spawn) para rodar funções do nível do módulo.

    Criado no primeiro uso. Se o filho morrer (`BrokenProcessPool`), a chamada falha e a próxima
    cria outro, sem deixar o motor quebrado até reiniciar o backend.
    """

    def __init__(self, init: Callable[..., None] | None = None, initargs: tuple = ()) -> None:
        self._init = init
        self._initargs = initargs
        self._pool: ProcessPoolExecutor | None = None
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        with self._lock:
            return self._pool is not None

    def _get(self) -> ProcessPoolExecutor:
        with self._lock:
            if self._pool is None:
                self._pool = ProcessPoolExecutor(
                    max_workers=1,
                    mp_context=multiprocessing.get_context("spawn"),
                    initializer=_child_start,
                    initargs=(self._init, *self._initargs),
                )
                with _live_lock:
                    _live_pools.add(self._pool)
            return self._pool

    def _discard(self, pool: ProcessPoolExecutor, *, terminate: bool = True) -> bool:
        with self._lock:
            if self._pool is not pool:
                return False  # outra chamada já encerrou este pool
            self._pool = None
        with _live_lock:
            _live_pools.discard(pool)
        _shutdown(pool, terminate=terminate)
        return True

    def run(self, fn: Callable, *args):
        """Roda `fn(*args)` no filho; exceções do filho sobem como vieram."""
        pool = self._get()
        try:
            return pool.submit(fn, *args).result()
        except BrokenProcessPool as exc:
            if not self._discard(pool):
                raise RuntimeError("o processo do modelo foi encerrado") from exc
            raise ModelProcessExited("o processo do modelo terminou inesperadamente") from exc

    def close(self, *, terminate: bool = True) -> None:
        """Encerra o filho (se houver), liberando a memória dele; o próximo `run` cria outro."""
        with self._lock:
            pool = self._pool
        if pool is not None:
            self._discard(pool, terminate=terminate)
