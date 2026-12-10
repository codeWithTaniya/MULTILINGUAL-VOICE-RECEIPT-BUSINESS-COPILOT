"""Multilingual voice recognition subpackage (Hindi, English, Hinglish)."""

from input_processing.voice.audio_utils import (
    DEFAULT_MAX_AUDIO_BYTES,
    SUPPORTED_AUDIO_EXTENSIONS,
    AudioValidationError,
    prepare_audio_stream,
    temporary_audio_file,
    validate_audio_input,
)
from input_processing.voice.transcriber import (
    SUPPORTED_LANGUAGES,
    UncertaintyThresholds,
    VoiceModelConfig,
    VoiceTranscriber,
    clear_model_cache,
    get_whisper_model,
    transcribe_audio_bytes,
)

__all__ = [
    "AudioValidationError",
    "DEFAULT_MAX_AUDIO_BYTES",
    "SUPPORTED_AUDIO_EXTENSIONS",
    "SUPPORTED_LANGUAGES",
    "UncertaintyThresholds",
    "VoiceModelConfig",
    "VoiceTranscriber",
    "clear_model_cache",
    "get_whisper_model",
    "prepare_audio_stream",
    "temporary_audio_file",
    "transcribe_audio_bytes",
    "validate_audio_input",
]
