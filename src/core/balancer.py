from dataclasses import dataclass
from pydub import AudioSegment

from src.core.loudness import gain_db_to_match, apply_gain_with_peak_limit


@dataclass
class VolumeBalancer:
    target_rms_dbfs: float = -20.0
    peak_limit_dbfs: float = -1.0
    lookahead_ms: int = 5

    def balance(self, audio: AudioSegment) -> AudioSegment:
        # Giữ lại đường đi RMS đơn giản (legacy)
        if len(audio) == 0:
            return audio
        current_rms_dbfs = audio.dBFS if audio.dBFS is not None else -float("inf")
        gain_needed_db = self.target_rms_dbfs - current_rms_dbfs
        return apply_gain_with_peak_limit(audio, gain_needed_db, self.peak_limit_dbfs)

    def match_to_reference(self, audio: AudioSegment, reference_beat: AudioSegment) -> AudioSegment:
        if len(audio) == 0:
            return audio
        gain_db = gain_db_to_match(audio, reference_beat)
        return apply_gain_with_peak_limit(audio, gain_db, self.peak_limit_dbfs)
