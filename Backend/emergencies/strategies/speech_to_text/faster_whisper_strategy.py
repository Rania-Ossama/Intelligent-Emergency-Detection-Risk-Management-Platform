from functools import lru_cache

from django.conf import settings

from .base import (
    SpeechToTextStrategy,
    TranscriptionResult,
)


class TranscriptionError(Exception):
    """Raised when speech-to-text processing fails."""


@lru_cache(maxsize=2)
def load_whisper_model(model_size, device, compute_type):
    """
    Load and cache the model.

    The same model is reused instead of loading it
    for every emergency report.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise TranscriptionError(
            "faster-whisper is not installed in this environment."
        ) from exc

    return WhisperModel(
        model_size,
        device=device,
        compute_type=compute_type,
    )


class FasterWhisperStrategy(SpeechToTextStrategy):

    def __init__(self):
        self.model_size = getattr(
            settings,
            "SPEECH_TO_TEXT_MODEL",
            "small"
        )

        self.device = getattr(
            settings,
            "SPEECH_TO_TEXT_DEVICE",
            "cpu"
        )

        self.compute_type = getattr(
            settings,
            "SPEECH_TO_TEXT_COMPUTE_TYPE",
            "int8"
        )

    def transcribe(
        self,
        audio_path: str,
        language=None
    ) -> TranscriptionResult:
        """
        Transcribe recorded audio using Faster Whisper.

        If language is None, the model detects the language.
        Otherwise, it uses the supplied language code.
        """

        try:
            model = load_whisper_model(
                self.model_size,
                self.device,
                self.compute_type
            )

            segments, information = model.transcribe(
                audio_path,
                language=language,
                task="transcribe",
                beam_size=5,
                vad_filter=True,
            )

            # iterate over segment generator to collect full transcript
            transcript_parts = [
                segment.text.strip()
                for segment in segments
                if segment.text.strip()
            ]

            transcript = " ".join(transcript_parts).strip()

            if not transcript:
                raise TranscriptionError(
                    "No speech could be recognized."
                )

            return TranscriptionResult(
                text=transcript,
                detected_language=information.language,
                duration_seconds=information.duration,
            )

        except TranscriptionError:
            raise

        except Exception as exc:
            raise TranscriptionError(
                "Speech transcription failed."
            ) from exc
