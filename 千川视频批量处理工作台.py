import os
import shutil
import subprocess
import threading
import queue
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm"}

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("千川视频批量处理工作台")
        self.geometry("780x600")
        self.minsize(700, 520)
        self.q = queue.Queue()
        self.running = False
        self._build()
        self.after(150, self._poll)

    def _build(self):
        pad = {"padx": 10, "pady": 6}
        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)

        ttk.Label(root, text="千川视频批量处理工作台", font=("Microsoft YaHei UI", 16, "bold")).pack(anchor="w")
        ttk.Label(root, text="批量统一封装与编码；保留原始画面内容，不提供规避平台识别的处理。", foreground="#555").pack(anchor="w", pady=(2, 12))

        form = ttk.Frame(root)
        form.pack(fill="x")
        ttk.Label(form, text="输入文件夹").grid(row=0, column=0, sticky="w", **pad)
        self.in_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.in_var).grid(row=0, column=1, sticky="ew", **pad)
        ttk.Button(form, text="浏览…", command=self.pick_in).grid(row=0, column=2, **pad)

        ttk.Label(form, text="输出文件夹").grid(row=1, column=0, sticky="w", **pad)
        self.out_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.out_var).grid(row=1, column=1, sticky="ew", **pad)
        ttk.Button(form, text="浏览…", command=self.pick_out).grid(row=1, column=2, **pad)
        form.columnconfigure(1, weight=1)

        opts = ttk.LabelFrame(root, text="处理设置", padding=10)
        opts.pack(fill="x", pady=8)
        self.recursive = tk.BooleanVar(value=True)
        self.audio = tk.BooleanVar(value=True)
        self.overwrite = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts, text="包含子文件夹", variable=self.recursive).grid(row=0, column=0, sticky="w", padx=8, pady=4)
        ttk.Checkbutton(opts, text="音频统一为 AAC（无音轨的视频跳过）", variable=self.audio).grid(row=0, column=1, sticky="w", padx=8, pady=4)
        ttk.Checkbutton(opts, text="覆盖同名输出文件（谨慎）", variable=self.overwrite).grid(row=1, column=0, sticky="w", padx=8, pady=4)
        ttk.Label(opts, text="视频编码：H.264（libx264）｜画面尺寸与帧率：保留源文件｜输出容器：MP4").grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=6)

        actions = ttk.Frame(root)
        actions.pack(fill="x", pady=8)
        self.start_btn = ttk.Button(actions, text="开始批量处理", command=self.start)
        self.start_btn.pack(side="left")
        self.open_btn = ttk.Button(actions, text="打开输出文件夹", command=self.open_output)
        self.open_btn.pack(side="left", padx=8)

        self.progress = ttk.Progressbar(root, mode="determinate")
        self.progress.pack(fill="x", pady=(6, 2))
        self.status = tk.StringVar(value="等待开始")
        ttk.Label(root, textvariable=self.status).pack(anchor="w")

        log_frame = ttk.LabelFrame(root, text="处理日志", padding=8)
        log_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.log = tk.Text(log_frame, height=14, wrap="word", state="disabled")
        self.log.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(log_frame, command=self.log.yview)
        scroll.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scroll.set)

        ttk.Label(root, text="提示：请仅处理你拥有或获授权使用的素材。建议先用少量文件测试画质与声音。", foreground="#666").pack(anchor="w", pady=(8, 0))

    def pick_in(self):
        p = filedialog.askdirectory(title="选择原视频文件夹")
        if p: self.in_var.set(p)

    def pick_out(self):
        p = filedialog.askdirectory(title="选择输出文件夹")
        if p: self.out_var.set(p)

    def write_log(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        if self.running: return
        src, dst = self.in_var.get().strip(), self.out_var.get().strip()
        if not src or not os.path.isdir(src):
            messagebox.showerror("输入错误", "请选择有效的输入文件夹。"); return
        if not dst:
            messagebox.showerror("输出错误", "请选择输出文件夹。"); return
        # In the packaged EXE, FFmpeg binaries are bundled under _MEIPASS\\ffmpeg.
        bundle_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        bundled_ffmpeg = os.path.join(bundle_dir, "ffmpeg", "ffmpeg.exe")
        bundled_ffprobe = os.path.join(bundle_dir, "ffmpeg", "ffprobe.exe")
        ffmpeg = bundled_ffmpeg if os.path.isfile(bundled_ffmpeg) else shutil.which("ffmpeg")
        ffprobe = bundled_ffprobe if os.path.isfile(bundled_ffprobe) else shutil.which("ffprobe")
        if not ffmpeg or not ffprobe:
            messagebox.showerror("缺少 FFmpeg", "没有检测到 ffmpeg / ffprobe。\n请先安装 FFmpeg，并将其 bin 目录加入 PATH，然后重新打开本程序。")
            return
        files = []
        walker = os.walk(src) if self.recursive.get() else [(src, [], os.listdir(src))]
        for folder, _, names in walker:
            for name in names:
                if os.path.splitext(name)[1].lower() in VIDEO_EXTS:
                    full = os.path.join(folder, name)
                    if os.path.abspath(full) != os.path.abspath(dst):
                        files.append(full)
        if not files:
            messagebox.showinfo("没有找到视频", "所选文件夹中没有找到支持的视频文件。"); return
        os.makedirs(dst, exist_ok=True)
        self.running = True
        self.start_btn.configure(state="disabled")
        self.progress["maximum"] = len(files)
        self.progress["value"] = 0
        self.status.set(f"准备处理 {len(files)} 个视频…")
        threading.Thread(target=self.worker, args=(files, src, dst, ffmpeg, ffprobe, self.audio.get(), self.overwrite.get()), daemon=True).start()

    def worker(self, files, src, dst, ffmpeg, ffprobe, audio_on, overwrite):
        ok, failed, skipped = 0, 0, 0
        report = []
        for i, path in enumerate(files, 1):
            rel = os.path.relpath(path, src)
            stem = os.path.splitext(rel)[0]
            out_path = os.path.join(dst, stem + ".mp4")
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            if os.path.exists(out_path) and not overwrite:
                skipped += 1
                self.q.put(("log", f"[跳过] 已存在：{rel}"))
                report.append((rel, "跳过：输出已存在", out_path))
                self.q.put(("progress", i, len(files), f"处理进度 {i}/{len(files)}"))
                continue

            cmd = [ffprobe, "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path]
            try:
                probe = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                has_audio = "audio" in probe.stdout.lower()
                command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y" if overwrite else "-n", "-i", path,
                           "-map", "0:v:0", "-map", "0:a?"]
                command += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"]
                if audio_on and has_audio:
                    command += ["-c:a", "aac", "-b:a", "192k"]
                else:
                    command += ["-c:a", "copy"]
                command += ["-movflags", "+faststart", out_path]
                result = subprocess.run(command, capture_output=True, text=True)
                if result.returncode == 0 and os.path.exists(out_path):
                    ok += 1
                    report.append((rel, "成功", out_path))
                    self.q.put(("log", f"[成功] {rel}"))
                else:
                    failed += 1
                    err = (result.stderr or "未知错误").strip().splitlines()
                    reason = err[-1][:240] if err else "未知错误"
                    report.append((rel, "失败：" + reason, out_path))
                    self.q.put(("log", f"[失败] {rel}：{reason}"))
            except Exception as e:
                failed += 1
                report.append((rel, "失败：" + str(e), out_path))
                self.q.put(("log", f"[失败] {rel}：{e}"))
            self.q.put(("progress", i, len(files), f"处理进度 {i}/{len(files)}"))

        try:
            import csv
            report_path = os.path.join(dst, "处理报告.csv")
            with open(report_path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow(["原文件", "结果", "输出文件"])
                w.writerows(report)
            self.q.put(("log", f"报告已保存：{report_path}"))
        except Exception as e:
            self.q.put(("log", f"[警告] 报告生成失败：{e}"))
        self.q.put(("done", ok, failed, skipped))

    def _poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "log":
                    self.write_log(item[1])
                elif item[0] == "progress":
                    _, val, total, msg = item
                    self.progress["maximum"] = total
                    self.progress["value"] = val
                    self.status.set(msg)
                elif item[0] == "done":
                    _, ok, failed, skipped = item
                    self.running = False
                    self.start_btn.configure(state="normal")
                    self.status.set(f"完成：成功 {ok}，失败 {failed}，跳过 {skipped}")
                    messagebox.showinfo("处理完成", f"成功：{ok}\n失败：{failed}\n跳过：{skipped}\n\n请检查输出文件夹和处理报告。")
        except queue.Empty:
            pass
        self.after(150, self._poll)

    def open_output(self):
        p = self.out_var.get().strip()
        if p and os.path.isdir(p):
            os.startfile(p)
        else:
            messagebox.showinfo("提示", "请先选择一个已存在的输出文件夹。")

if __name__ == "__main__":
    App().mainloop()
