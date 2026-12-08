
from pathlib import Path

from django.core.exceptions import ValidationError


# Maximum audio upload size: 15 MB
MAX_AUDIO_SIZE = 15 * 1024 * 1024


# Supported audio formats and their file signatures.
# We check file contents, not only the extension.
AUDIO_SIGNATURES = {
    ".webm": lambda data: data.startswith(b"\x1a\x45\xdf\xa3"),

    ".wav": lambda data: (
        data.startswith(b"RIFF") and data[8:12] == b"WAVE"
    ),

    ".mp3": lambda data: (
        data.startswith(b"ID3")
        or (
            len(data) >= 2
            and data[0] == 0xFF
            and (data[1] & 0xE0) == 0xE0
        )
    ),

    ".m4a": lambda data: (
        len(data) >= 8 and data[4:8] == b"ftyp"
    ),

    ".ogg": lambda data: data.startswith(b"OggS"),

    ".flac": lambda data: data.startswith(b"fLaC"),
}


def validate_audio_upload(uploaded_file):
    """
    Validate an uploaded audio file.

    Checks:
    1. The file exists.
    2. The file is not empty.
    3. The file size is within the limit.
    4. The extension is supported.
    5. The file signature matches the extension.
    """

    if uploaded_file is None:
        raise ValidationError("No audio file was provided.")

    if uploaded_file.size == 0:
        raise ValidationError("The uploaded audio file is empty.")

    if uploaded_file.size > MAX_AUDIO_SIZE:
        raise ValidationError(
            "Audio file must not exceed 15 MB."
        )

    extension = Path(uploaded_file.name).suffix.lower()

    if extension not in AUDIO_SIGNATURES:
        raise ValidationError(
            "Unsupported audio format. "
            "Supported formats: WEBM, WAV, MP3, M4A, OGG, FLAC."
        )

    # Read the file header to inspect its actual content.
    header = uploaded_file.read(16)

    # Reset the file pointer so other operations can read it.
    uploaded_file.seek(0)

    signature_checker = AUDIO_SIGNATURES[extension]

    if not signature_checker(header):
        raise ValidationError(
            "The file content does not match its extension."
        )

    return extension
