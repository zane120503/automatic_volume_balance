import threading
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

from src.core.balancer import VolumeBalancer
from src.core.loudness import integrated_lufs, true_peak_dbfs, gain_db_to_match
from src.utils.audio_io import load_audio, save_audio


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Automatic Volume Balance")
        self.geometry("640x360")

        self.input_var = tk.StringVar()
        self.beat_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.report_console_var = tk.BooleanVar(value=True)
        self.report_json_var = tk.BooleanVar(value=False)

        self._build_ui()

    def _build_ui(self) -> None:
        pad = 8
        # Input vocal
        tk.Label(self, text="Vocal (input)").grid(row=0, column=0, sticky="w", padx=pad, pady=pad)
        tk.Entry(self, textvariable=self.input_var, width=60).grid(row=0, column=1, padx=pad, pady=pad)
        tk.Button(self, text="Chọn...", command=self._pick_input).grid(row=0, column=2, padx=pad, pady=pad)
        # Beat reference
        tk.Label(self, text="Beat (reference)").grid(row=1, column=0, sticky="w", padx=pad, pady=pad)
        tk.Entry(self, textvariable=self.beat_var, width=60).grid(row=1, column=1, padx=pad, pady=pad)
        tk.Button(self, text="Chọn...", command=self._pick_beat).grid(row=1, column=2, padx=pad, pady=pad)
        # Output path
        tk.Label(self, text="Output").grid(row=2, column=0, sticky="w", padx=pad, pady=pad)
        tk.Entry(self, textvariable=self.output_var, width=60).grid(row=2, column=1, padx=pad, pady=pad)
        tk.Button(self, text="Lưu thành...", command=self._pick_output).grid(row=2, column=2, padx=pad, pady=pad)
        # Options
        tk.Checkbutton(self, text="In báo cáo ra console", variable=self.report_console_var).grid(row=3, column=1, sticky="w", padx=pad, pady=pad)
        tk.Checkbutton(self, text="Ghi báo cáo JSON cạnh file output", variable=self.report_json_var).grid(row=4, column=1, sticky="w", padx=pad, pady=0)
        # Run button
        self.run_btn = tk.Button(self, text="Chạy", command=self._run)
        self.run_btn.grid(row=5, column=1, padx=pad, pady=pad)
        # Log box
        self.log = tk.Text(self, height=10)
        self.log.grid(row=6, column=0, columnspan=3, sticky="nsew", padx=pad, pady=pad)

        # Grid weights
        self.grid_rowconfigure(6, weight=1)
        self.grid_columnconfigure(1, weight=1)

    def _pick_input(self) -> None:
        path = filedialog.askopenfilename(title="Chọn file vocal")
        if path:
            self.input_var.set(path)

    def _pick_beat(self) -> None:
        path = filedialog.askopenfilename(title="Chọn file beat")
        if path:
            self.beat_var.set(path)

    def _pick_output(self) -> None:
        path = filedialog.asksaveasfilename(title="Chọn nơi lưu output", defaultextension=".wav",
                                            filetypes=[("WAV", ".wav"), ("All Files", "*.*")])
        if path:
            self.output_var.set(path)

    def _log(self, text: str) -> None:
        self.log.insert(tk.END, text + "\n")
        self.log.see(tk.END)
        self.update_idletasks()

    def _run(self) -> None:
        # chạy nền để UI không treo
        self.run_btn.configure(state=tk.DISABLED)
        threading.Thread(target=self._run_pipeline, daemon=True).start()

    def _run_pipeline(self) -> None:
        try:
            input_path = Path(self.input_var.get())
            beat_path = Path(self.beat_var.get())
            output_path = Path(self.output_var.get())

            if not input_path.exists() or not beat_path.exists():
                raise FileNotFoundError("Vui lòng chọn đúng đường dẫn vocal và beat")
            if not output_path.parent.exists():
                output_path.parent.mkdir(parents=True, exist_ok=True)

            self._log("Đang tải file...")
            vocal = load_audio(input_path)
            beat = load_audio(beat_path)

            self._log("Đang đo LUFS...")
            lufs_vocal_in = integrated_lufs(vocal)
            lufs_beat = integrated_lufs(beat)
            gain_db = gain_db_to_match(vocal, beat)

            self._log(f"Vocal trước: {lufs_vocal_in:.2f} LUFS | Beat: {lufs_beat:.2f} LUFS | Gain: {gain_db:+.2f} dB")

            balancer = VolumeBalancer()
            matched = balancer.match_to_reference(vocal, beat)

            self._log("Đang đo sau xử lý...")
            lufs_vocal_out = integrated_lufs(matched)
            tp_out = true_peak_dbfs(matched)

            self._log(f"Vocal sau: {lufs_vocal_out:.2f} LUFS | True-peak: {tp_out:.2f} dBFS")

            save_audio(matched, output_path)
            self._log(f"Đã ghi: {output_path}")

            # Báo cáo trả về float chuẩn
            metrics_dict = {
                "vocal_lufs_before": float(lufs_vocal_in),
                "beat_lufs": float(lufs_beat),
                "applied_gain_db": float(gain_db),
                "vocal_lufs_after": float(lufs_vocal_out),
                "true_peak_after_dbfs": float(tp_out),
            }
            report_dict = {
                "input": str(input_path),
                "beat": str(beat_path),
                "output": str(output_path),
                "metrics": metrics_dict,
            }

            if self.report_console_var.get():
                self._log("=== Báo cáo ===")
                self._log(json.dumps(report_dict, ensure_ascii=False, indent=2))

            if self.report_json_var.get():
                json_path = output_path.with_suffix("")
                json_path = json_path.with_name(json_path.name + "_report.json")
                with open(json_path, "w", encoding="utf-8") as f:
                    json.dump(report_dict, f, ensure_ascii=False, indent=2)
                self._log(f"Đã ghi báo cáo: {json_path}")

            messagebox.showinfo("Hoàn tất", f"Xong: {output_path}")
        except Exception as e:
            messagebox.showerror("Lỗi", str(e))
            self._log(f"Lỗi: {e}")
        finally:
            self.run_btn.configure(state=tk.NORMAL)


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
