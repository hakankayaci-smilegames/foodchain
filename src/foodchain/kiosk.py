"""Touchscreen kiosk. Run with: uv run python -m foodchain.kiosk"""

import argparse
import tkinter as tk
from tkinter import ttk

import cv2
from PIL import Image, ImageTk
import tkinter.font as tkfont

from foodchain.app import all_records, first_lot_codes
from foodchain.kiosk_core import load_passport
from foodchain.qr import QRWorker


BG = "#071426"
DETAIL_BG = "#f4f7fc"
INK = "#111827"
MUTED = "#526174"
ACCENT = "#2563eb"
WHITE = "#ffffff"
ALERT = "#b42318"


class Kiosk:
    def __init__(self, root: tk.Tk, camera_index: int, windowed: bool):
        self.root = root
        self.camera_index = camera_index
        self.capture = None
        self.camera_after = None
        self.reset_after = None
        self.frame_number = 0
        self.preview_image = None
        self.qr_worker = QRWorker()

        root.title("FoodChain · Gıda pasaportu")
        root.configure(bg=BG)
        root.geometry("1180x760")
        root.minsize(800, 480)
        if not windowed:
            root.attributes("-fullscreen", True)
            # labwc/XWayland on Raspberry Pi OS can ignore the request made before the window maps.
            root.after(800, lambda: root.attributes("-fullscreen", True))
        root.bind("<Escape>", lambda _: root.attributes("-fullscreen", False))
        root.bind("<ButtonPress>", self._touch)
        root.bind("<KeyPress>", self._touch)
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.font_family = self._font_family()
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TNotebook", background=DETAIL_BG, borderwidth=0)
        style.configure("TNotebook.Tab", font=(self.font_family, 12, "bold"), padding=(18, 11), background="#e4eaf3", foreground=INK)
        style.map("TNotebook.Tab", background=[("selected", WHITE)], foreground=[("selected", ACCENT)])
        header = tk.Frame(root, bg=BG, height=68)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="Gıda Atlası", font=(self.font_family, 19, "bold"), fg=WHITE, bg=BG).pack(side="left", padx=28, pady=12)
        tk.Label(header, text="SENTETİK PROTOTİP", font=(self.font_family, 10, "bold"), fg="#b9c9de", bg=BG).pack(side="right", padx=28)

        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.show_scan()

    def _touch(self, _event=None):
        if self.reset_after is not None:
            self.root.after_cancel(self.reset_after)
            self.reset_after = self.root.after(120_000, self.show_scan)

    @staticmethod
    def _font_family():
        families = set(tkfont.families())
        for candidate in ("helvetica", "nimbus sans l", "urw gothic l", "clean"):
            if candidate in families:
                return candidate
        return "TkDefaultFont"

    def _clear(self):
        for child in self.body.winfo_children():
            child.destroy()

    def _button(self, parent, text, command, *, primary=False):
        return tk.Button(parent, text=text, command=command, font=(self.font_family, 14, "bold"),
                         bg=ACCENT if primary else WHITE, fg=WHITE if primary else INK,
                         activebackground="#1d4ed8" if primary else "#eaf0fb",
                         activeforeground=WHITE if primary else INK, relief="flat", bd=0,
                         padx=18, pady=12, cursor="hand2")

    def show_scan(self):
        if self.reset_after is not None:
            self.root.after_cancel(self.reset_after)
            self.reset_after = None
        self.stop_camera()
        self._clear()
        page = tk.Frame(self.body, bg=BG)
        page.pack(fill="both", expand=True, padx=32, pady=18)
        tk.Label(page, text="Ürünü okutun", font=(self.font_family, 26, "bold"),
                 fg=WHITE, bg=BG, anchor="center").pack(fill="x", pady=(0, 4))
        tk.Label(page, text="Ürünün üzerindeki QR kodunu kameraya gösterin", font=(self.font_family, 13),
                 fg="#c2cee0", bg=BG, anchor="center").pack(fill="x", pady=(0, 18))

        columns = tk.Frame(page, bg=BG)
        columns.pack(fill="both", expand=True)
        columns.grid_columnconfigure(0, weight=3)
        columns.grid_columnconfigure(1, weight=2)
        columns.grid_rowconfigure(0, weight=1)

        camera_panel = tk.Frame(columns, bg="#10233d", highlightthickness=1, highlightbackground="#2d4568")
        camera_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 24))
        self.preview = tk.Label(camera_panel, text="Kamera açılıyor…", font=(self.font_family, 18),
                                fg=WHITE, bg=INK)
        self.preview.pack(fill="both", expand=True, padx=8, pady=8)

        side = tk.Frame(columns, bg=BG)
        side.grid(row=0, column=1, sticky="nsew")
        self.status = tk.Label(side, text="QR kodunu kameraya gösterin.",
                               font=(self.font_family, 12), fg="#d4deec", bg=BG,
                               anchor="w", justify="left", wraplength=330)
        self.status.pack(fill="x", pady=(0, 8))

        tk.Label(side, text="Demo ürünleri", font=(self.font_family, 16, "bold"),
                 fg=WHITE, bg=BG, anchor="w").pack(fill="x", pady=(0, 8))
        # Large catalogs must not become hundreds of buttons: show at most three shortcuts,
        # preferring products the dataset marks as featured. Scanning stays the main path.
        codes = first_lot_codes()
        products = sorted(all_records("products"), key=lambda p: (not p.get("featured"), p["id"]))
        for product in [p for p in products if p["id"] in codes][:3]:
            code = codes[product["id"]]
            self._button(side, product["name"], lambda value=code: self.show_passport(value), primary=True).pack(fill="x", pady=4)

        self._button(side, "Kodu elle gir", self._manual_dialog, primary=True).pack(fill="x", pady=(6, 0))
        self.start_camera()

    def _manual_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Parti kodu")
        dialog.configure(bg=WHITE)
        dialog.geometry("420x220")
        dialog.transient(self.root)
        dialog.grab_set()
        tk.Label(dialog, text="Parti kodunu girin", font=(self.font_family, 20, "bold"),
                 bg=WHITE, fg=INK).pack(padx=20, pady=(20, 12))
        entry = tk.Entry(dialog, font=(self.font_family, 18), relief="solid", bd=1)
        entry.pack(fill="x", padx=20, ipady=8)

        def submit(_event=None):
            code = entry.get()
            dialog.destroy()
            self.show_passport(code)

        entry.bind("<Return>", submit)
        self._button(dialog, "Ürünü aç", submit, primary=True).pack(fill="x", padx=20, pady=14)
        entry.focus_set()

    def start_camera(self):
        self.capture = cv2.VideoCapture(self.camera_index)
        if not self.capture.isOpened():
            self.capture.release()
            self.capture = None
            self.preview.config(text="Kamera bulunamadı")
            self.status.config(text="Kamera açılamadı. Demo ürünlerinden birini seçebilir veya parti kodunu girebilirsiniz.", fg="#ffd1ca")
            return
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._camera_tick()

    def _camera_tick(self):
        if self.capture is None:
            return
        code = self.qr_worker.take_result()
        if code:
            self.show_passport(code)
            if self.capture is None:
                return
        ok, frame = self.capture.read()
        if ok:
            self.frame_number += 1
            self.qr_worker.submit(frame)
            width = max(1, self.preview.winfo_width() - 16)
            height = max(1, self.preview.winfo_height() - 16)
            scale = min(width / frame.shape[1], height / frame.shape[0])
            frame = cv2.resize(frame, (max(1, int(frame.shape[1] * scale)), max(1, int(frame.shape[0] * scale))))
            self.preview_image = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
            self.preview.config(image=self.preview_image, text="")
        else:
            self.status.config(text="Görüntü alınamıyor. Demo ürünlerinden birini seçebilir veya parti kodunu girebilirsiniz.", fg="#ffd1ca")
        self.camera_after = self.root.after(80, self._camera_tick)

    def stop_camera(self):
        if self.camera_after is not None:
            self.root.after_cancel(self.camera_after)
            self.camera_after = None
        if self.capture is not None:
            self.capture.release()
            self.capture = None
        self.qr_worker.clear()
        self.preview_image = None

    def show_passport(self, code: str):
        try:
            passport = load_passport(code)
        except ValueError as exc:
            self.status.config(text=str(exc), fg=ALERT)
            return
        self.stop_camera()
        self._clear()
        self.reset_after = self.root.after(120_000, self.show_scan)
        product = passport["product"]

        toolbar = tk.Frame(self.body, bg=DETAIL_BG)
        toolbar.pack(fill="x", padx=24, pady=(16, 10))
        self._button(toolbar, "← Yeni ürün okut", self.show_scan).pack(side="left")
        tk.Label(toolbar, text=f"PARTİ  {passport['lot_id']}", font=(self.font_family, 13, "bold"),
                 fg=MUTED, bg=DETAIL_BG).pack(side="right")

        canvas = tk.Canvas(self.body, bg=DETAIL_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        content = tk.Frame(canvas, bg=DETAIL_BG)
        window = canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
        canvas.bind("<MouseWheel>", lambda event: canvas.yview_scroll(-int(event.delta / 120), "units"))
        self._swipe_y = None
        canvas.bind("<ButtonPress-1>", lambda event: setattr(self, "_swipe_y", event.y))
        canvas.bind("<B1-Motion>", lambda event: self._swipe_scroll(canvas, event.y))

        tk.Label(content, text=product["name"], font=(self.font_family, 26, "bold"),
                 fg=INK, bg=DETAIL_BG, anchor="w").pack(fill="x", padx=24, pady=(6, 8))
        tk.Label(content, text="İçerik, üretim geçmişi ve kaynak bilgileri bu partinin kaydından yüklenir.",
                 font=(self.font_family, 12), fg=MUTED, bg=DETAIL_BG, anchor="w").pack(fill="x", padx=24, pady=(0, 12))

        notebook = ttk.Notebook(content)
        notebook.pack(fill="both", expand=True, padx=24, pady=(0, 22))
        summary = tk.Frame(notebook, bg=WHITE, padx=22, pady=18)
        chain = tk.Frame(notebook, bg=WHITE, padx=22, pady=18)
        sources = tk.Frame(notebook, bg=WHITE, padx=22, pady=18)
        notebook.add(summary, text="  Ürün özeti  ")
        notebook.add(chain, text="  Üretim ve taşıma  ")
        notebook.add(sources, text="  Kaynak kayıtları  ")

        warning_text = {"gluten": "Gluten içerir", "süt": "Süt içerir", "fındık": "Fındık içerir",
                        "sert kabuklu meyve": "Sert kabuklu meyve içerir", "yer fıstığı": "Yer fıstığı içerir",
                        "yumurta": "Yumurta içerir", "susam": "Susam içerir", "soya": "Soya içerir",
                        "bilgi_yetersiz": "Alerjen beyanı eksik; içermediği veya güvenli olduğu söylenemez."}
        tk.Label(summary, text="İçindekiler", font=(self.font_family, 16, "bold"), fg=INK, bg=WHITE, anchor="w").pack(fill="x", pady=(0, 5))
        self._line(summary, ", ".join(product["ingredients"]))
        tk.Label(summary, text="Alerjen bilgisi", font=(self.font_family, 16, "bold"), fg=INK, bg=WHITE, anchor="w").pack(fill="x", pady=(14, 5))
        for warning in product["warnings"]:
            self._line(summary, warning_text.get(warning, warning), color=ALERT)
        self._line(summary, f"Karbonhidrat: 100 g'da {product['carbs_per_100g']} g · {product.get('serving_g', 30)} g porsiyonda {product['carbs_per_serving_g']} g.", color=INK)
        self._line(summary, "Beslenme bilgisi genel ürün bilgisidir; kişisel sağlık önerisi değildir.", color=MUTED)
        self._line(summary, "Tüm ürün ve kuruluş bilgileri sentetik demo verisidir.", color=MUTED)

        type_names = {"farm": "Tarla", "facility": "İşleme tesisi", "production_line": "Üretim hattı", "ingredient_lot": "Hammadde", "production": "Üretim", "finished_lot": "Paketli ürün", "transport": "Taşıma", "market": "Market"}
        descriptions = {
            "farm": "Hammaddenin yetiştirildiği yer",
            "facility": "Ürünün işlendiği tesis",
            "production_line": "Tesiste ürünün üretildiği hat",
            "ingredient_lot": "Üretimde kullanılan girdi",
            "production": "Hammaddelerin ürüne dönüştüğü aşama",
            "finished_lot": "Bu QR kodun gösterdiği ürün partisi",
            "transport": "Ürünün tesisten markete taşınması",
            "market": "Ürünün ulaştığı satış noktası",
        }
        for node in passport["history"]:
            row = tk.Frame(chain, bg="#f4f7fc", padx=14, pady=10)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=type_names.get(node["type"], "Tedarik zinciri adımı"), font=(self.font_family, 11, "bold"), fg=ACCENT, bg="#f4f7fc", anchor="w").pack(fill="x")
            tk.Label(row, text=node["label"], font=(self.font_family, 14, "bold"), fg=INK, bg="#f4f7fc", anchor="w", justify="left", wraplength=760).pack(fill="x", pady=(3, 1))
            tk.Label(row, text=descriptions.get(node["type"], "Ürün geçmişi kaydı"), font=(self.font_family, 11), fg=MUTED, bg="#f4f7fc", anchor="w").pack(fill="x")

        for missing_id in passport.get("missing_evidence", []):
            self._line(sources, f"Bir kaynak belgesi kayıtlarda bulunamadı ({missing_id}). Bu adım belgeyle desteklenmiyor.", color=ALERT)
        for evidence in passport["evidence"]:
            tk.Label(sources, text=evidence["title"], font=(self.font_family, 14, "bold"), fg=INK, bg=WHITE, anchor="w", justify="left", wraplength=760).pack(fill="x", pady=(10, 2))
            tk.Label(sources, text=evidence["body"], font=(self.font_family, 12), fg=MUTED, bg=WHITE, anchor="w", justify="left", wraplength=760).pack(fill="x")
            tk.Frame(sources, bg="#dce4ef", height=1).pack(fill="x", pady=8)

    def _section(self, parent, title: str, column: int):
        frame = tk.Frame(parent, bg=WHITE, padx=18, pady=14)
        frame.grid(row=0, column=column, sticky="nsew", padx=(0, 8) if column == 0 else (8, 0))
        tk.Label(frame, text=title, font=(self.font_family, 18, "bold"), fg=INK,
                 bg=WHITE, anchor="w").pack(fill="x", pady=(0, 8))
        return frame

    def _line(self, parent, text: str, color: str = INK):
        tk.Label(parent, text=text, font=(self.font_family, 13), fg=color, bg=WHITE,
                 anchor="w", justify="left", wraplength=460).pack(fill="x", pady=3)

    def _swipe_scroll(self, canvas, y: int):
        if self._swipe_y is not None:
            canvas.yview_scroll(int((self._swipe_y - y) / 20), "units")
        self._swipe_y = y

    def close(self):
        self.stop_camera()
        self.qr_worker.stop()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="FoodChain yerel kiosk")
    parser.add_argument("--camera", type=int, default=0, help="OpenCV kamera indeksi")
    parser.add_argument("--windowed", action="store_true", help="Geliştirme için pencereli aç")
    args = parser.parse_args()
    root = tk.Tk()
    Kiosk(root, args.camera, args.windowed)
    root.mainloop()


if __name__ == "__main__":
    main()
