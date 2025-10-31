from typing import Tuple

import numpy as np
import pyloudnorm as pyln
from pydub import AudioSegment


def _audiosegment_to_float_array(audio: AudioSegment) -> Tuple[np.ndarray, int]:
    samples = np.array(audio.get_array_of_samples())
    channels = audio.channels
    if channels > 1:
        samples = samples.reshape((-1, channels))
    # Chuẩn hóa về [-1, 1]
    max_int = float(1 << (8 * audio.sample_width - 1))
    y = samples.astype(np.float32) / max_int
    return y, audio.frame_rate


def integrated_lufs(audio: AudioSegment) -> float:
    y, sr = _audiosegment_to_float_array(audio)
    meter = pyln.Meter(sr, block_size=0.400, filter_class="K-weighting")
    return meter.integrated_loudness(y)


def true_peak_dbfs(audio: AudioSegment) -> float:
    y, sr = _audiosegment_to_float_array(audio)
    # Không dùng meter.true_peak do phiên bản này không có
    # Dùng peak theo mẫu:
    peak = np.max(np.abs(y))
    tp_dbfs = 20.0 * np.log10(max(peak, 1e-12))
    return tp_dbfs


def gain_db_to_match(source: AudioSegment, reference: AudioSegment) -> float:
    lufs_src = integrated_lufs(source)
    lufs_ref = integrated_lufs(reference)
    return lufs_ref - lufs_src


def apply_gain_with_peak_limit(audio: AudioSegment, gain_db: float, peak_limit_dbfs: float = -1.0) -> AudioSegment:
    adjusted = audio.apply_gain(gain_db)
    # Sau khi tăng gain, đo peak sample để hạn chế clipping rõ ràng hơn
    try:
        tp_after = true_peak_dbfs(adjusted)
    except Exception:
        tp_after = getattr(adjusted, "max_dBFS", adjusted.dBFS)
    overshoot = tp_after - peak_limit_dbfs
    if overshoot > 0:
        adjusted = adjusted.apply_gain(-overshoot)
    return adjusted
