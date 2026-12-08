
import os
import tempfile

from .audio_validation_service import validate_audio_upload

from emergencies.strategies.speech_to_text.faster_whisper_strategy import (
    FasterWhisperStrategy,
)


def transcribe_uploaded_audio(uploaded_file, language=None):
    """
    Validate and transcribe an uploaded audio file.

    The raw audio is stored temporarily and deleted
    after transcription.
    """

    # Step 1: Validate the uploaded file
    extension = validate_audio_upload(uploaded_file)

    temporary_path = None

    try:
        # Step 2: Create a temporary file
        with tempfile.NamedTemporaryFile(
            suffix=extension,
            prefix="emergency_audio_",
            delete=False
        ) as temporary_file:

            temporary_path = temporary_file.name

            # Step 3: Copy uploaded audio into temporary storage
            for chunk in uploaded_file.chunks():
                temporary_file.write(chunk)

        # Step 4: Choose the transcription strategy
        transcriber = FasterWhisperStrategy()

        # Step 5: Transcribe the audio
        result = transcriber.transcribe(
            temporary_path,
            language=language
        )

        return result

    finally:
        # Step 6: Always delete the temporary audio file
        if temporary_path and os.path.exists(temporary_path):
            os.remove(temporary_path)
