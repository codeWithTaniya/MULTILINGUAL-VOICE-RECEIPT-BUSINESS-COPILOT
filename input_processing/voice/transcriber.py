"""Multilingual voice recognition wrapper using Faster-Whisper."""

from dataclasses import dataclass
import inspect
import math
import re
import threading
from typing import Any, Callable, Iterable

from input_processing.schemas import TranscriptSegment, VoiceTranscriptionResult
from input_processing.voice.audio_utils import temporary_audio_file

SUPPORTED_LANGUAGES: frozenset[str] = frozenset({"hi", "en"})

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LATIN_RE = re.compile(r"[A-Za-z]")

_MODEL_CACHE: dict[tuple[Any, ...], Any] = {}
_MODEL_CACHE_LOCK = threading.Lock()


@dataclass(frozen=True)
class VoiceModelConfig:
    """Configuration for loading and caching a Faster-Whisper model."""

    model_size: str = "small"
    device: str = "cpu"
    compute_type: str = "int8"
    cpu_threads: int = 0
    num_workers: int = 1
    download_root: str | None = None
    local_files_only: bool = False

    def cache_key(self) -> tuple[Any, ...]:
        return (
            self.model_size,
            self.device,
            self.compute_type,
            self.cpu_threads,
            self.num_workers,
            self.download_root,
            self.local_files_only,
        )


@dataclass(frozen=True)
class UncertaintyThresholds:
    """Thresholds used to flag unreliable or unclear speech without guessing."""

    avg_logprob_min: float = -0.8
    no_speech_prob_max: float = 0.6
    min_segment_confidence: float = 0.45
    min_overall_confidence: float = 0.50
    compression_ratio_max: float = 2.4
    min_language_probability: float = 0.50
    secondary_language_min_prob: float = 0.20


def _default_model_factory(config: VoiceModelConfig) -> Any:
    """Lazily import Faster-Whisper and instantiate WhisperModel."""
    from faster_whisper import WhisperModel

    return WhisperModel(
        config.model_size,
        device=config.device,
        compute_type=config.compute_type,
        cpu_threads=config.cpu_threads,
        num_workers=config.num_workers,
        download_root=config.download_root,
        local_files_only=config.local_files_only,
    )


def get_whisper_model(
    config: VoiceModelConfig | None = None,
    *,
    model_factory: Callable[[VoiceModelConfig], Any] | None = None,
) -> Any:
    """Return a cached WhisperModel instance for the given configuration."""
    resolved_config = config or VoiceModelConfig()
    key = resolved_config.cache_key()

    with _MODEL_CACHE_LOCK:
        cached = _MODEL_CACHE.get(key)
        if cached is not None:
            return cached

        factory = model_factory or _default_model_factory
        model = factory(resolved_config)
        _MODEL_CACHE[key] = model
        return model


def clear_model_cache() -> None:
    """Clear all cached WhisperModel instances."""
    with _MODEL_CACHE_LOCK:
        _MODEL_CACHE.clear()


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _compute_segment_confidence(
    avg_logprob: float | None,
    no_speech_prob: float | None,
) -> float:
    """Convert Whisper log-probability and no-speech probability into [0, 1]."""
    if avg_logprob is not None:
        base_conf = _clamp(math.exp(min(avg_logprob, 0.0)))
    elif no_speech_prob is not None:
        base_conf = _clamp(1.0 - no_speech_prob)
    else:
        base_conf = 1.0

    if no_speech_prob is not None:
        speech_factor = _clamp(1.0 - max(0.0, no_speech_prob - 0.2) * 0.5)
        base_conf = _clamp(base_conf * speech_factor)

    return round(base_conf, 4)


def _normalize_language_hint(language_hint: str | None) -> tuple[str | None, bool]:
    """Normalize optional user/caller language hint into Whisper language arg."""
    if language_hint is None:
        return None, False

    cleaned = language_hint.strip().lower()
    if not cleaned or cleaned in {"auto", "hinglish", "hi-en", "en-hi"}:
        return None, cleaned in {"hinglish", "hi-en", "en-hi"}

    return cleaned, False


def _detect_languages_and_code_switching(
    transcript: str,
    raw_segments: list[Any],
    info: Any,
    *,
    explicit_hinglish: bool,
    secondary_lang_min_prob: float,
) -> tuple[list[str], bool]:
    """Identify spoken/script languages (Hindi, English, Hinglish) from ASR output."""
    languages: list[str] = []

    def _add_lang(code: str | None) -> None:
        if not code:
            return
        normalized = code.strip().lower()
        if normalized and normalized not in languages:
            languages.append(normalized)

    info_lang = getattr(info, "language", None)
    _add_lang(info_lang)

    for seg in raw_segments:
        _add_lang(getattr(seg, "language", None))

    all_probs = getattr(info, "all_language_probs", None) or []
    for lang_code, prob in all_probs:
        if (
            isinstance(lang_code, str)
            and lang_code.strip().lower() in SUPPORTED_LANGUAGES
            and float(prob) >= secondary_lang_min_prob
        ):
            _add_lang(lang_code)

    has_devanagari = bool(_DEVANAGARI_RE.search(transcript))
    has_latin = bool(_LATIN_RE.search(transcript))
    mixed_scripts = has_devanagari and has_latin

    if mixed_scripts:
        _add_lang("hi")
        _add_lang("en")

    is_code_switched = (
        mixed_scripts
        or explicit_hinglish
        or len([lang for lang in languages if lang in SUPPORTED_LANGUAGES]) > 1
    )

    if explicit_hinglish:
        _add_lang("hi")
        _add_lang("en")

    return languages, is_code_switched


def _build_transcribe_kwargs(
    model: Any,
    *,
    whisper_language: str | None,
    vad_filter: bool,
    beam_size: int,
    initial_prompt: str | None,
) -> dict[str, Any]:
    """Build kwargs accepted by WhisperModel.transcribe (and simple test mocks)."""
    kwargs: dict[str, Any] = {
        "language": whisper_language,
        "task": "transcribe",
        "vad_filter": vad_filter,
        "beam_size": beam_size,
        "multilingual": whisper_language is None,
    }
    if initial_prompt:
        kwargs["initial_prompt"] = initial_prompt

    try:
        sig = inspect.signature(model.transcribe)
    except (TypeError, ValueError):
        return kwargs

    params = sig.parameters
    accepts_var_kw = any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
    )
    if accepts_var_kw:
        return kwargs

    return {k: v for k, v in kwargs.items() if k in params}


class VoiceTranscriber:
    """Service that validates audio bytes, caches the Whisper model, and flags uncertainty."""

    def __init__(
        self,
        model_config: VoiceModelConfig | None = None,
        thresholds: UncertaintyThresholds | None = None,
        *,
        model: Any | None = None,
        model_factory: Callable[[VoiceModelConfig], Any] | None = None,
    ) -> None:
        self.model_config = model_config or VoiceModelConfig()
        self.thresholds = thresholds or UncertaintyThresholds()
        self._injected_model = model
        self._model_factory = model_factory

    def _get_model(self) -> Any:
        if self._injected_model is not None:
            return self._injected_model
        return get_whisper_model(
            self.model_config,
            model_factory=self._model_factory,
        )

    def transcribe_bytes(
        self,
        audio_bytes: bytes,
        filename: str,
        *,
        language_hint: str | None = None,
        vad_filter: bool = True,
        beam_size: int = 5,
        initial_prompt: str | None = None,
    ) -> VoiceTranscriptionResult:
        """Transcribe audio bytes and return segments, languages, and uncertainty flags."""
        whisper_language, explicit_hinglish = _normalize_language_hint(language_hint)
        model = self._get_model()
        transcribe_kwargs = _build_transcribe_kwargs(
            model,
            whisper_language=whisper_language,
            vad_filter=vad_filter,
            beam_size=beam_size,
            initial_prompt=initial_prompt,
        )

        with temporary_audio_file(audio_bytes, filename) as temp_path:
            raw_segments_iter, info = model.transcribe(
                str(temp_path),
                **transcribe_kwargs,
            )
            raw_segments = list(raw_segments_iter)

        return self._build_result(
            raw_segments=raw_segments,
            info=info,
            filename=filename,
            explicit_hinglish=explicit_hinglish,
        )

    def _build_result(
        self,
        *,
        raw_segments: list[Any],
        info: Any,
        filename: str,
        explicit_hinglish: bool,
    ) -> VoiceTranscriptionResult:
        info_lang = getattr(info, "language", None)
        if isinstance(info_lang, str):
            info_lang = info_lang.strip().lower() or None

        lang_prob_raw = getattr(info, "language_probability", None)
        lang_prob = (
            _clamp(float(lang_prob_raw)) if lang_prob_raw is not None else None
        )
        duration_raw = getattr(info, "duration", None)
        duration_sec = (
            max(0.0, float(duration_raw)) if duration_raw is not None else None
        )

        segments: list[TranscriptSegment] = []
        uncertain_segments: list[TranscriptSegment] = []
        transcript_parts: list[str] = []
        uncertainty_reasons: list[str] = []

        for raw_seg in raw_segments:
            seg_text = str(getattr(raw_seg, "text", "") or "").strip()
            start_sec = max(0.0, float(getattr(raw_seg, "start", 0.0) or 0.0))
            end_sec = max(start_sec, float(getattr(raw_seg, "end", start_sec) or start_sec))

            seg_lang = getattr(raw_seg, "language", None) or info_lang
            if isinstance(seg_lang, str):
                seg_lang = seg_lang.strip().lower() or None

            avg_logprob_raw = getattr(raw_seg, "avg_logprob", None)
            avg_logprob = float(avg_logprob_raw) if avg_logprob_raw is not None else None

            no_speech_raw = getattr(raw_seg, "no_speech_prob", None)
            no_speech_prob = (
                _clamp(float(no_speech_raw)) if no_speech_raw is not None else None
            )

            compression_raw = getattr(raw_seg, "compression_ratio", None)
            compression_ratio = (
                float(compression_raw) if compression_raw is not None else None
            )

            confidence = _compute_segment_confidence(avg_logprob, no_speech_prob)
            is_uncertain = self._is_segment_uncertain(
                text=seg_text,
                confidence=confidence,
                avg_logprob=avg_logprob,
                no_speech_prob=no_speech_prob,
                compression_ratio=compression_ratio,
            )

            segment = TranscriptSegment(
                text=seg_text,
                start_sec=round(start_sec, 3),
                end_sec=round(end_sec, 3),
                language=seg_lang,
                confidence=confidence,
                avg_logprob=avg_logprob,
                no_speech_prob=no_speech_prob,
                is_uncertain=is_uncertain,
            )
            segments.append(segment)
            if is_uncertain:
                uncertain_segments.append(segment)
            if seg_text:
                transcript_parts.append(seg_text)

        original_transcript = " ".join(transcript_parts).strip()

        detected_languages, is_code_switched = _detect_languages_and_code_switching(
            original_transcript,
            raw_segments,
            info,
            explicit_hinglish=explicit_hinglish,
            secondary_lang_min_prob=self.thresholds.secondary_language_min_prob,
        )

        if segments:
            overall_confidence = round(
                sum(seg.confidence for seg in segments) / len(segments),
                4,
            )
        else:
            overall_confidence = 0.0

        if not original_transcript:
            uncertainty_reasons.append("empty_transcript")
        if uncertain_segments:
            uncertainty_reasons.append("uncertain_segments")
        if overall_confidence < self.thresholds.min_overall_confidence:
            uncertainty_reasons.append("low_overall_confidence")
        if (
            lang_prob is not None
            and lang_prob < self.thresholds.min_language_probability
        ):
            uncertainty_reasons.append("low_language_probability")
        if (
            info_lang is not None
            and info_lang not in SUPPORTED_LANGUAGES
            and not is_code_switched
        ):
            uncertainty_reasons.append("unsupported_language")

        needs_clarification = bool(uncertainty_reasons)
        clarification_prompt = self._build_clarification_prompt(
            original_transcript=original_transcript,
            uncertain_segments=uncertain_segments,
            uncertainty_reasons=uncertainty_reasons,
            detected_languages=detected_languages,
        )

        all_language_probs = getattr(info, "all_language_probs", None)
        metadata: dict[str, Any] = {
            "filename": filename,
            "model_size": self.model_config.model_size,
            "language_probability": lang_prob,
            "uncertainty_reasons": uncertainty_reasons,
        }
        if all_language_probs is not None:
            metadata["all_language_probs"] = [
                [str(code), round(float(prob), 4)] for code, prob in all_language_probs
            ]

        return VoiceTranscriptionResult(
            original_transcript=original_transcript,
            detected_languages=detected_languages,
            is_code_switched=is_code_switched,
            confidence=overall_confidence,
            segments=segments,
            uncertain_segments=uncertain_segments,
            duration_sec=round(duration_sec, 3) if duration_sec is not None else None,
            needs_clarification=needs_clarification,
            clarification_prompt=clarification_prompt,
            metadata=metadata,
        )

    def _is_segment_uncertain(
        self,
        *,
        text: str,
        confidence: float,
        avg_logprob: float | None,
        no_speech_prob: float | None,
        compression_ratio: float | None,
    ) -> bool:
        if not text:
            return True
        if (
            avg_logprob is not None
            and avg_logprob < self.thresholds.avg_logprob_min
        ):
            return True
        if (
            no_speech_prob is not None
            and no_speech_prob > self.thresholds.no_speech_prob_max
        ):
            return True
        if confidence < self.thresholds.min_segment_confidence:
            return True
        if (
            compression_ratio is not None
            and compression_ratio > self.thresholds.compression_ratio_max
        ):
            return True
        return False

    @staticmethod
    def _build_clarification_prompt(
        *,
        original_transcript: str,
        uncertain_segments: list[TranscriptSegment],
        uncertainty_reasons: list[str],
        detected_languages: list[str],
    ) -> str | None:
        if not uncertainty_reasons:
            return None

        if not original_transcript:
            return (
                "No clear speech was detected in the audio. "
                "Please record again or type the message clearly."
            )

        if "unsupported_language" in uncertainty_reasons:
            langs = ", ".join(detected_languages) or "unknown"
            return (
                f"Detected language ({langs}) may not be Hindi or English. "
                "Please confirm the transcript or repeat in Hindi, English, or Hinglish."
            )

        if uncertain_segments:
            ranges = ", ".join(
                f"{seg.start_sec:.1f}s-{seg.end_sec:.1f}s"
                for seg in uncertain_segments[:3]
            )
            return (
                f"Parts of the audio ({ranges}) were unclear. "
                "Please repeat or confirm the exact items, quantities, or amounts."
            )

        return (
            "Audio confidence was low. "
            "Please confirm the transcript or repeat the unclear details."
        )


def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str,
    *,
    language_hint: str | None = None,
    model_config: VoiceModelConfig | None = None,
    thresholds: UncertaintyThresholds | None = None,
    vad_filter: bool = True,
    beam_size: int = 5,
    initial_prompt: str | None = None,
) -> VoiceTranscriptionResult:
    """Convenience helper to transcribe audio bytes using the cached Whisper model."""
    transcriber = VoiceTranscriber(
        model_config=model_config,
        thresholds=thresholds,
    )
    return transcriber.transcribe_bytes(
        audio_bytes,
        filename,
        language_hint=language_hint,
        vad_filter=vad_filter,
        beam_size=beam_size,
        initial_prompt=initial_prompt,
    )
