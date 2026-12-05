"""Whisper do ditado em um processo descartável, criado quando a gravação começa."""

from __future__ import annotations

import logging
import os
import threading
from copy import copy
from pathlib import Path
from typing import TYPE_CHECKING

from whisper_ditado.child_process import ChildProcess, ModelProcessExited
from whisper_ditado.vocab import Vocabulary

if TYPE_CHECKING:
    import numpy as np

    from whisper_ditado.transcriber import TextTranscription, Transcriber, TranscriberOptions


# Cada processo pertence a um único DictationProcess e conserva o modelo entre ditados.
_transcriber: Transcriber | None = None


def _prepare(opts: TranscriberOptions, words: Path, substitutions: Path) -> None:
    global _transcriber
    if _transcriber is None:
        from whisper_ditado.dictation import make_transcriber

        logging.basicConfig(format="%(levelname)s %(message)s")
        logging.getLogger("ditado").setLevel(logging.DEBUG if os.environ.get("DITADO_DEBUG") == "1" else logging.INFO)
        _transcriber = make_transcriber(opts, Vocabulary(words, substitutions))


def _transcribe(opts: TranscriberOptions, words: Path, substitutions: Path,
                audio: np.ndarray) -> tuple[TextTranscription, Vocabulary]:
    _prepare(opts, words, substitutions)
    result = _transcriber.transcribe_text_result(audio)
    # A coleta usa o vocabulário que produziu este texto, inclusive se os arquivos mudarem
    # durante a colagem. O tokenizer do modelo fica no filho.
    used_vocab = copy(_transcriber.vocab)
    used_vocab.tokenizer = None
    return result, used_vocab


class DictationProcess:
    def __init__(self, opts: TranscriberOptions, vocab: Vocabulary) -> None:
        self.opts = opts
        self.vocab = vocab
        self._child = ChildProcess()
        self._working = threading.Lock()

    @property
    def running(self) -> bool:
        return self._child.running

    def _run(self, fn, *args):
        request = (fn, self.opts, self.vocab.vocab_path, self.vocab.subs_path, *args)
        with self._working:
            try:
                return self._child.run(*request)
            except ModelProcessExited:
                # O áudio permanece no pai até a resposta. Só ele cola, uma única vez.
                return self._child.run(*request)

    def prepare(self) -> None:
        """Carrega e aquece o modelo antes da primeira inferência."""
        try:
            self._run(_prepare)
        except Exception:
            self.close()
            raise

    def transcribe_text_result(self, audio: np.ndarray) -> TextTranscription:
        result, self.vocab = self._run(_transcribe, audio)
        return result

    def transcribe_text(self, audio: np.ndarray) -> str:
        return self.transcribe_text_result(audio).text

    def close(self) -> None:
        # Em repouso o filho sai normalmente para liberar também os semáforos nativos.
        # Se o aquecimento de uma captura cancelada travou, interrompe o processo.
        self._child.close(terminate=self._working.locked())
