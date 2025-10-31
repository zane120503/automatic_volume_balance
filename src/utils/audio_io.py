from pathlib import Path
from typing import Union

from pydub import AudioSegment

PathLike = Union[str, Path]


def load_audio(path: PathLike) -> AudioSegment:
    return AudioSegment.from_file(str(path))


def save_audio(audio: AudioSegment, path: PathLike) -> None:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    audio.export(str(out_path), format=out_path.suffix.lstrip(".") or "wav")
