import argparse
import json
from pathlib import Path

from src.core.balancer import VolumeBalancer
from src.core.loudness import integrated_lufs, true_peak_dbfs, gain_db_to_match
from src.utils.audio_io import load_audio, save_audio


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cân bằng âm lượng tự động: match audio theo file beat (LUFS)"
    )
    parser.add_argument("--input", required=True, help="Đường dẫn tệp audio vào")
    parser.add_argument("--beat", required=True, help="Đường dẫn tệp beat tham chiếu")
    parser.add_argument("--output", required=True, help="Đường dẫn tệp đầu ra")
    parser.add_argument(
        "--peak-limit",
        type=float,
        default=-1.0,
        help="Giới hạn true-peak (dBFS) để tránh clipping, mặc định -1 dBFS",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="In báo cáo LUFS/true-peak trước/sau ra console",
    )
    parser.add_argument(
        "--report-json",
        type=str,
        default=None,
        help="Ghi báo cáo LUFS/true-peak dưới dạng JSON vào đường dẫn này",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    input_path = Path(args.input)
    beat_path = Path(args.beat)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    vocal = load_audio(input_path)
    beat = load_audio(beat_path)

    # Đo trước khi xử lý
    lufs_vocal_in = integrated_lufs(vocal)
    lufs_beat = integrated_lufs(beat)
    gain_db = gain_db_to_match(vocal, beat)

    balancer = VolumeBalancer(peak_limit_dbfs=args.peak_limit)
    matched = balancer.match_to_reference(vocal, beat)

    # Đo sau khi xử lý
    lufs_vocal_out = integrated_lufs(matched)
    tp_out = true_peak_dbfs(matched)

    save_audio(matched, output_path)

    report = {
        "input": str(input_path),
        "beat": str(beat_path),
        "output": str(output_path),
        "metrics": {
            "vocal_lufs_before": lufs_vocal_in,
            "beat_lufs": lufs_beat,
            "applied_gain_db": gain_db,
            "vocal_lufs_after": lufs_vocal_out,
            "true_peak_after_dbfs": tp_out,
            "peak_limit_dbfs": args.peak_limit,
        },
    }

    if args.report:
        print("=== Báo cáo cân bằng âm lượng ===")
        print(f"Vocal (trước): {lufs_vocal_in:.2f} LUFS")
        print(f"Beat (tham chiếu): {lufs_beat:.2f} LUFS")
        print(f"Gain áp dụng: {gain_db:+.2f} dB")
        print(f"Vocal (sau): {lufs_vocal_out:.2f} LUFS")
        print(f"True-peak (sau): {tp_out:.2f} dBFS")
        print(f"Giới hạn đặt: {args.peak_limit:.2f} dBFS")

    if args.report_json:
        report_path = Path(args.report_json)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"Đã ghi tệp: {output_path}")


if __name__ == "__main__":
    main()
