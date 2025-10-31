# Automatic Volume Balance

Dự án Python giúp cân bằng âm lượng tự động cho tệp âm thanh.

## Mục tiêu
- Phát hiện mức âm lượng và điều chỉnh về ngưỡng mục tiêu nhất quán.
- Hỗ trợ xử lý hàng loạt tệp.

## Yêu cầu hệ thống
- Python 3.10+
- ffmpeg (khuyến nghị) để `pydub` đọc/ghi nhiều định dạng.

## Cài đặt nhanh
```bash
# Windows PowerShell
./scripts/setup_venv.ps1
```

## Chạy match theo beat (CLI)
```bash
# Sau khi kích hoạt venv
python -m src.main \
  --input samples/vocal.wav \
  --beat samples/beat.wav \
  --output outputs/vocal_matched.wav \
  --peak-limit -1 \
  --report \
  --report-json outputs/report.json
```

- `--report`: In báo cáo LUFS/true-peak trước/sau ra console.
- `--report-json`: Ghi báo cáo (JSON) vào đường dẫn chỉ định.

## Chạy bằng GUI (Tkinter)
```bash
# Sau khi kích hoạt venv
python -m src.gui.app
```
- Chọn Vocal, Beat, chọn đường dẫn lưu Output, bật/tắt báo cáo JSON và nhấn "Chạy".

## Cấu trúc thư mục
```
src/
  core/
    balancer.py
    loudness.py
  gui/
    app.py
  utils/
    audio_io.py
  __init__.py
  main.py
tests/
scripts/
```

## Ghi chú
- Sử dụng `pyloudnorm` (EBU R128) để đo LUFS; `pydub` để áp gain và ghi file.
