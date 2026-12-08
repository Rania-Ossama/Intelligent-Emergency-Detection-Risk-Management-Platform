
from abc import ABC, abstractmethod

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TranscriptionResult:
    """
    Standard result returned by every transcription strategy.
    """

    text: str
    detected_language: Optional[str]
    duration_seconds: Optional[float]


class SpeechToTextStrategy(ABC):
    """
    Common interface for speech-to-text providers.
    """

    @abstractmethod
    def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None
    ) -> TranscriptionResult:
        """
        Convert an audio file into text.
        """
        pass
