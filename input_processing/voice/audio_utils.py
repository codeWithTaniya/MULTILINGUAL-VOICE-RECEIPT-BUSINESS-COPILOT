"""Audio validation and temporary file helpers for voice transcription."""

from contextlib import contextmanager
import io
import os
from pathlib import Path
import tempfile
from typing import Iterator

import av

SUPPORTED_AUDIO_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".wav",
        ".mp3",
        ".m4a",
        ".ogg",
        ".opus",
        ".flac",
        ".webm",
        ".aac",
        ".mp4",
    }
)

DEFAULT_MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB


class AudioValidationError(ValueError):
    """Raised when uploaded audio bytes or filename fail validation."""


def validate_audio_input(
    audio_bytes: bytes,
    filename: str,
    *,
    max_bytes: int = DEFAULT_MAX_AUDIO_BYTES,
    allowed_extensions: frozenset[str] | set[str] = SUPPORTED_AUDIO_EXTENSIONS,
) -> str:
    """Validate raw audio bytes and filename, returning the normalized file extension."""
    if not isinstance(audio_bytes, (bytes, bytearray)):
        raise AudioValidationError("Audio payload must be bytes.")
    if len(audio_bytes) == 0:
        raise AudioValidationError("Audio payload cannot be empty.")
    if max_bytes <= 0:
        raise AudioValidationError("max_bytes must be positive.")
    if len(audio_bytes) > max_bytes:
        raise AudioValidationError(
            f"Audio payload exceeds maximum allowed size of {max_bytes} bytes."
        )

    if not isinstance(filename, str) or not filename.strip():
        raise AudioValidationError("Audio filename cannot be empty.")

    ext = Path(filename.strip()).suffix.lower()
    if not ext:
        raise AudioValidationError(
            "Audio filename must include a supported file extension."
        )
    if ext not in allowed_extensions:
        supported = ", ".join(sorted(allowed_extensions))
        raise AudioValidationError(
            f"Unsupported audio format '{ext}'. Supported formats: {supported}"
        )

    validate_audio_content(bytes(audio_bytes))
    return ext


def validate_audio_content(audio_bytes: bytes) -> None:
    """Verify that audio_bytes contains a valid container with at least one decodable audio frame."""
    try:
        with av.open(io.BytesIO(audio_bytes)) as container:
            audio_streams = [s for s in container.streams if s.type == "audio"]
            if not audio_streams:
                raise AudioValidationError("No audio stream found in uploaded file.")
            for frame in container.decode(audio=0):
                if frame is not None:
                    return
            raise AudioValidationError("Audio stream contains no decodable frames.")
    except AudioValidationError:
        raise
    except Exception as exc:
        raise AudioValidationError(f"Invalid or corrupt audio content: {exc}") from exc


def prepare_audio_stream(
    audio_bytes: bytes,
    filename: str,
    *,
    max_bytes: int = DEFAULT_MAX_AUDIO_BYTES,
    allowed_extensions: frozenset[str] | set[str] = SUPPORTED_AUDIO_EXTENSIONS,
) -> io.BytesIO:
    """Validate audio bytes and wrap them in a named in-memory BytesIO stream."""
    validate_audio_input(
        audio_bytes,
        filename,
        max_bytes=max_bytes,
        allowed_extensions=allowed_extensions,
    )
    stream = io.BytesIO(bytes(audio_bytes))
    stream.name = Path(filename.strip()).name
    return stream


@contextmanager
def temporary_audio_file(
    audio_bytes: bytes,
    filename: str,
    *,
    max_bytes: int = DEFAULT_MAX_AUDIO_BYTES,
    allowed_extensions: frozenset[str] | set[str] = SUPPORTED_AUDIO_EXTENSIONS,
) -> Iterator[Path]:
    """Write validated audio bytes to a temporary file and remove it on exit.

    The file handle is closed before yielding so Windows decoders (PyAV/FFmpeg)
    can reopen the path without sharing-violation errors.
    """
    ext = validate_audio_input(
        audio_bytes,
        filename,
        max_bytes=max_bytes,
        allowed_extensions=allowed_extensions,
    )
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=ext,
            delete=False,
        ) as handle:
            handle.write(audio_bytes)
            tmp_path = handle.name
        yield Path(tmp_path)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
