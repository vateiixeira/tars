"""Ditado na GPU com fala sintética e encerramento do processo entre dois usos."""

import multiprocessing
import os
import signal
import time

import pytest

from tests.helpers.tts import synth
from whisper_ditado.dictation_process import DictationProcess
from whisper_ditado.transcriber import TranscriberOptions
from whisper_ditado.vocab import Vocabulary


def _child_pids():
    return {child.pid for child in multiprocessing.active_children()}


@pytest.mark.gpu
def test_dictation_process_releases_child_and_resumes_with_current_vocabulary(tmp_path, monkeypatch):
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    audio = synth("Preciso fazer o deploy no staging")
    words, subs = tmp_path / "vocabulario.txt", tmp_path / "substituicoes.txt"
    words.write_text("deploy\nstaging\n")
    subs.write_text("staging => ambiente de homologação\n")
    initial_pids = _child_pids()
    model = DictationProcess(TranscriberOptions(), Vocabulary(words, subs))
    try:
        assert not (_child_pids() - initial_pids)
        model.prepare()
        first_pid, = _child_pids() - initial_pids
        result = model.transcribe_text_result(audio)
        assert "staging" in result.raw_text.lower()
        assert "ambiente de homologação" in result.text.lower()
        assert _child_pids() - initial_pids == {first_pid}

        model.close()
        deadline = time.monotonic() + 10
        while first_pid in _child_pids() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert first_pid not in _child_pids()

        subs.write_text("staging => ambiente de testes\n")
        assert "ambiente de testes" in model.transcribe_text(audio).lower()
        second_pid, = _child_pids() - initial_pids
        assert second_pid != first_pid
        assert model.vocab.subs["staging"] == "ambiente de testes"

        # Uma queda entre dois atalhos não pode descartar a próxima fala.
        os.kill(second_pid, signal.SIGKILL)
        assert "ambiente de testes" in model.transcribe_text(audio).lower()
    finally:
        model.close()
