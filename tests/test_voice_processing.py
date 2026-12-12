"""Unit tests for multilingual voice recognition (Hindi, English, Hinglish)."""

from types import SimpleNamespace
import pytest

from input_processing.schemas import TranscriptSegment, VoiceTranscriptionResult
from input_processing.voice import (
    AudioValidationError,
    UncertaintyThresholds,
    VoiceModelConfig,
    VoiceTranscriber,
    clear_model_cache,
    get_whisper_model,
    prepare_audio_stream,
    temporary_audio_file,
    transcribe_audio_bytes,
    validate_audio_input,
)


def _make_segment(
    text: str,
    start: float = 0.0,
    end: float = 1.5,
    avg_logprob: float = -0.15,
    no_speech_prob: float = 0.05,
    compression_ratio: float = 1.2,
    language: str | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        text=text,
        start=start,
        end=end,
        avg_logprob=avg_logprob,
        no_speech_prob=no_speech_prob,
        compression_ratio=compression_ratio,
        language=language,
    )


def _make_info(
    language: str = "en",
    language_probability: float = 0.96,
    duration: float = 2.5,
    all_language_probs: list[tuple[str, float]] | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        language=language,
        language_probability=language_probability,
        duration=duration,
        all_language_probs=all_language_probs,
    )


class _MockWhisperModel:
    def __init__(self, segments, info) -> None:
        self._segments = segments
        self._info = info
        self.calls: list[tuple[str, dict]] = []

    def transcribe(self, audio: str, **kwargs):
        self.calls.append((audio, kwargs))
        return iter(self._segments), self._info


@pytest.fixture(autouse=True)
def _reset_cache():
    clear_model_cache()
    yield
    clear_model_cache()


def _generate_valid_wav_bytes() -> bytes:
    import io
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 1600)
    return buf.getvalue()


def test_validate_audio_input_accepts_supported_extensions(monkeypatch):
    monkeypatch.setattr("input_processing.voice.audio_utils.validate_audio_content", lambda _: None)
    assert validate_audio_input(b"RIFF....", "voice_note.WAV") == ".wav"
    assert validate_audio_input(b"ID3....", "clip.mp3") == ".mp3"
    assert validate_audio_input(b"oggdata", "whatsapp.ogg") == ".ogg"


def test_validate_audio_content_real_pyav():
    valid_wav = _generate_valid_wav_bytes()
    assert validate_audio_input(valid_wav, "valid.wav") == ".wav"

    with pytest.raises(AudioValidationError, match="Invalid or corrupt audio content"):
        validate_audio_input(b"not-real-audio-data", "corrupt.wav")

    # Valid PNG container has a video stream, no audio stream
    import io
    from PIL import Image

    png_buf = io.BytesIO()
    Image.new("RGB", (10, 10), color="white").save(png_buf, format="PNG")
    with pytest.raises(AudioValidationError, match="No audio stream"):
        validate_audio_input(png_buf.getvalue(), "image.mp4")


def test_validate_audio_input_rejects_invalid_inputs():
    with pytest.raises(AudioValidationError, match="empty"):
        validate_audio_input(b"", "note.wav")

    with pytest.raises(AudioValidationError, match="filename"):
        validate_audio_input(b"audio", "   ")

    with pytest.raises(AudioValidationError, match="extension"):
        validate_audio_input(b"audio", "no_extension")

    with pytest.raises(AudioValidationError, match="Unsupported audio format"):
        validate_audio_input(b"audio", "receipt.pdf")

    with pytest.raises(AudioValidationError, match="maximum allowed size"):
        validate_audio_input(b"123456", "clip.wav", max_bytes=4)


def test_audio_helpers_stream_and_temp_file_cleanup(monkeypatch):
    monkeypatch.setattr("input_processing.voice.audio_utils.validate_audio_content", lambda _: None)
    stream = prepare_audio_stream(b"fake-wav-bytes", "folder/sample.wav")
    assert stream.read() == b"fake-wav-bytes"
    assert stream.name == "sample.wav"

    captured_path = None
    with temporary_audio_file(b"fake-mp3-bytes", "order.mp3") as path:
        captured_path = path
        assert path.exists()
        assert path.suffix == ".mp3"
        assert path.read_bytes() == b"fake-mp3-bytes"

    assert captured_path is not None
    assert not captured_path.exists()


def test_transcribe_hindi_preserves_original_script_and_timestamps():
    segments = [
        _make_segment("रमेश ने 2 पैकेट पार्ले-जी खरीदे", start=0.0, end=2.4, avg_logprob=-0.12),
    ]
    info = _make_info(language="hi", language_probability=0.95, duration=2.4)
    mock_model = _MockWhisperModel(segments, info)

    transcriber = VoiceTranscriber(model=mock_model)
    valid_wav = _generate_valid_wav_bytes()
    result = transcriber.transcribe_bytes(valid_wav, "hindi_sale.wav", language_hint="hi")

    assert isinstance(result, VoiceTranscriptionResult)
    assert result.original_transcript == "रमेश ने 2 पैकेट पार्ले-जी खरीदे"
    assert result.detected_languages == ["hi"]
    assert result.is_code_switched is False
    assert result.duration_sec == 2.4
    assert result.needs_clarification is False
    assert result.clarification_prompt is None
    assert len(result.segments) == 1
    assert isinstance(result.segments[0], TranscriptSegment)
    assert result.segments[0].start_sec == 0.0
    assert result.segments[0].end_sec == 2.4
    assert result.segments[0].language == "hi"
    assert result.segments[0].is_uncertain is False
    assert mock_model.calls[0][1]["language"] == "hi"


def test_transcribe_english_returns_segments_and_confidence():
    segments = [
        _make_segment("Add 5 kg sugar", start=0.0, end=1.2, avg_logprob=-0.10),
        _make_segment("to inventory", start=1.2, end=2.1, avg_logprob=-0.18),
    ]
    info = _make_info(language="en", language_probability=0.98, duration=2.1)
    mock_model = _MockWhisperModel(segments, info)

    transcriber = VoiceTranscriber(model=mock_model)
    valid_wav = _generate_valid_wav_bytes()
    result = transcriber.transcribe_bytes(valid_wav, "restock.wav", language_hint="en")

    assert result.original_transcript == "Add 5 kg sugar to inventory"
    assert result.detected_languages == ["en"]
    assert result.is_code_switched is False
    assert result.needs_clarification is False
    assert len(result.segments) == 2
    assert result.segments[1].start_sec == 1.2
    assert result.segments[1].end_sec == 2.1
    assert result.confidence > 0.8


def test_transcribe_hinglish_detects_code_switching_and_preserves_text():
    segments = [
        _make_segment("राजू को 3 Parle-G", start=0.0, end=1.6, avg_logprob=-0.16, language="hi"),
        _make_segment("udhaar pe de do", start=1.6, end=3.0, avg_logprob=-0.20, language="en"),
    ]
    info = _make_info(
        language="hi",
        language_probability=0.78,
        duration=3.0,
        all_language_probs=[("hi", 0.78), ("en", 0.21)],
    )
    mock_model = _MockWhisperModel(segments, info)

    transcriber = VoiceTranscriber(model=mock_model)
    valid_wav = _generate_valid_wav_bytes()
    result = transcriber.transcribe_bytes(valid_wav, "hinglish.wav")

    assert result.original_transcript == "राजू को 3 Parle-G udhaar pe de do"
    assert result.is_code_switched is True
    assert set(result.detected_languages) == {"hi", "en"}
    assert result.needs_clarification is False
    assert mock_model.calls[0][1]["language"] is None
    assert mock_model.calls[0][1]["multilingual"] is True


def test_uncertain_segments_flagged_without_guessing_words():
    segments = [
        _make_segment("Suresh paid", start=0.0, end=1.1, avg_logprob=-0.15, no_speech_prob=0.05),
        _make_segment("??? rupees", start=1.1, end=2.5, avg_logprob=-1.45, no_speech_prob=0.25),
    ]
    info = _make_info(language="en", language_probability=0.91, duration=2.5)
    mock_model = _MockWhisperModel(segments, info)

    transcriber = VoiceTranscriber(model=mock_model)
    valid_wav = _generate_valid_wav_bytes()
    result = transcriber.transcribe_bytes(valid_wav, "noisy.wav")

    assert result.original_transcript == "Suresh paid ??? rupees"
    assert result.needs_clarification is True
    assert result.clarification_prompt is not None
    assert "1.1s-2.5s" in result.clarification_prompt
    assert len(result.uncertain_segments) == 1
    assert result.uncertain_segments[0].text == "??? rupees"
    assert result.uncertain_segments[0].is_uncertain is True
    assert result.segments[0].is_uncertain is False


def test_high_no_speech_and_compression_ratio_flag_uncertainty():
    segments = [
        _make_segment("noise", start=0.0, end=1.0, avg_logprob=-0.30, no_speech_prob=0.82),
        _make_segment("haan haan haan haan", start=1.0, end=2.0, avg_logprob=-0.25, compression_ratio=3.1),
    ]
    info = _make_info(language="hi", language_probability=0.88, duration=2.0)
    mock_model = _MockWhisperModel(segments, info)

    transcriber = VoiceTranscriber(
        model=mock_model,
        thresholds=UncertaintyThresholds(),
    )
    valid_wav = _generate_valid_wav_bytes()
    result = transcriber.transcribe_bytes(valid_wav, "bad_audio.wav")

    assert result.needs_clarification is True
    assert len(result.uncertain_segments) == 2
    assert all(seg.is_uncertain for seg in result.segments)


def test_empty_transcription_sets_clarification_required():
    info = _make_info(language="hi", language_probability=0.40, duration=1.5)
    mock_model = _MockWhisperModel([], info)

    transcriber = VoiceTranscriber(model=mock_model)
    valid_wav = _generate_valid_wav_bytes()
    result = transcriber.transcribe_bytes(valid_wav, "silent.wav")

    assert result.original_transcript == ""
    assert result.confidence == 0.0
    assert result.needs_clarification is True
    assert result.clarification_prompt is not None
    assert "empty_transcript" in result.metadata["uncertainty_reasons"]


def test_model_is_cached_across_requests(monkeypatch):
    load_count = 0
    mock_model = _MockWhisperModel(
        [_make_segment("Hello", start=0.0, end=0.8)],
        _make_info(language="en", language_probability=0.99, duration=0.8),
    )

    def _fake_factory(config: VoiceModelConfig):
        nonlocal load_count
        load_count += 1
        return mock_model

    monkeypatch.setattr(
        "input_processing.voice.transcriber._default_model_factory",
        _fake_factory,
    )

    cfg = VoiceModelConfig(model_size="small", device="cpu", compute_type="int8")
    valid_wav = _generate_valid_wav_bytes()
    first = transcribe_audio_bytes(valid_wav, "one.wav", model_config=cfg)
    second = transcribe_audio_bytes(valid_wav, "two.wav", model_config=cfg)

    assert load_count == 1
    assert first.original_transcript == "Hello"
    assert second.original_transcript == "Hello"

    other_cfg = VoiceModelConfig(model_size="base", device="cpu", compute_type="int8")
    get_whisper_model(other_cfg)
    assert load_count == 2
