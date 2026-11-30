"""Touchscreen kiosk. Run with: uv run python -m foodchain.kiosk"""

import argparse
import tkinter as tk
from tkinter import ttk

import cv2
from PIL import Image, ImageTk

from foodchain.app import all_records
from foodchain.kiosk_core import load_passport
from foodchain.qr import decode_frame


BG = "#f4f2eb"
INK = "#172022"
MUTED = "#586365"
ACCENT = "#156b57"
WHITE = "#ffffff"
ALERT = "#9d3a24"


class Kiosk:
    def __init__(self, root: tk.Tk, camera_index: int, windowed: bool):
        self.root = root
        self.camera_index = camera_index
        self.capture = None
        self.camera_after = None
        self.reset_after = None
        self.frame_number = 0
        self.preview_image = None

        root.title("FoodChain · Gıda pasaportu")
        root.configure(bg=BG)
        root.geometry("1080x720")
        root.minsize(800, 480)
        if not windowed:
            root.attributes("-fullscreen", True)
        root.bind("<Escape>", lambda _: root.attributes("-fullscreen", False))
        root.bind("<ButtonPress>", self._touch)
        root.bind("<KeyPress>", self._touch)
        root.protocol("WM_DELETE_WINDOW", self.close)

        header = tk.Frame(root, bg=INK, height=54)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="GIDA PASAPORTU", font=("DejaVu Sans", 17, "bold"), fg=WHITE, bg=INK).pack(side="left", padx=24, pady=10)
        tk.Label(header, text="SENTETİK DEMO", font=("DejaVu Sans", 11, "bold"), fg="#d8e9df", bg=INK).pack(side="right", padx=24)

        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.show_scan()

    def _touch(self, _event=None):
        if self.reset_after is not None:
            self.root.after_cancel(self.reset_after)
            self.reset_after = self.root.after(120_000, self.show_scan)

    def _clear(self):
        for child in self.body.winfo_children():
            child.destroy()

    def _button(self, parent, text, command, *, primary=False):
        return tk.Button(parent, text=text, command=command, font=("DejaVu Sans", 13, "bold"),
                         bg=ACCENT if primary else WHITE, fg=WHITE if primary else INK,
                         activebackground="#0f503f" if primary else "#e5e9e5",
                         activeforeground=WHITE if primary else INK, relief="flat", bd=0,
                         padx=16, pady=9, cursor="hand2")

    def show_scan(self):
        if self.reset_after is not None:
            self.root.after_cancel(self.reset_after)
            self.reset_after = None
        self.stop_camera()
        self._clear()
        page = tk.Frame(self.body, bg=BG)
        page.pack(fill="both", expand=True, padx=24, pady=12)
        tk.Label(page, text="Ürünün QR kodunu okutun", font=("DejaVu Sans", 22, "bold"),
                 fg=INK, bg=BG, anchor="w").pack(fill="x", pady=(0, 8))

        columns = tk.Frame(page, bg=BG)
        columns.pack(fill="both", expand=True)
        columns.grid_columnconfigure(0, weight=3)
        columns.grid_columnconfigure(1, weight=2)
        columns.grid_rowconfigure(0, weight=1)

        camera_panel = tk.Frame(columns, bg=INK)
        camera_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        self.preview = tk.Label(camera_panel, text="Kamera açılıyor…", font=("DejaVu Sans", 18),
                                fg=WHITE, bg=INK)
        self.preview.pack(fill="both", expand=True, padx=8, pady=8)

        side = tk.Frame(columns, bg=BG)
        side.grid(row=0, column=1, sticky="nsew")
        self.status = tk.Label(side, text="QR kodunu kameraya gösterin.",
                               font=("DejaVu Sans", 12), fg=MUTED, bg=BG,
                               anchor="w", justify="left", wraplength=330)
        self.status.pack(fill="x", pady=(0, 8))

        tk.Label(side, text="Demo ürünleri", font=("DejaVu Sans", 14, "bold"),
                 fg=INK, bg=BG, anchor="w").pack(fill="x", pady=(0, 4))
        for product in all_records("products"):
            code = f"FC-{product['id']}-A"
            self._button(side, product["name"], lambda value=code: self.show_passport(value)).pack(fill="x", pady=2)

        self._button(side, "Kodu elle gir", self._manual_dialog, primary=True).pack(fill="x", pady=(6, 0))
        self.start_camera()

    def _manual_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Parti kodu")
        dialog.configure(bg=BG)
        dialog.geometry("420x220")
        dialog.transient(self.root)
        dialog.grab_set()
        tk.Label(dialog, text="Parti kodunu girin", font=("DejaVu Sans", 20, "bold"),
                 bg=BG, fg=INK).pack(padx=20, pady=(20, 12))
        entry = tk.Entry(dialog, font=("DejaVu Sans", 18), relief="solid", bd=1)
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
            self.status.config(text="Kamera açılamadı. Demo ürünü seçin veya kod girin.", fg=ALERT)
            return
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._camera_tick()

    def _camera_tick(self):
        if self.capture is None:
            return
        ok, frame = self.capture.read()
        if ok:
            self.frame_number += 1
            if self.frame_number % 4 == 0:
                code = decode_frame(frame)
                if code:
                    self.show_passport(code)
                    return
            width = max(1, self.preview.winfo_width() - 16)
            height = max(1, self.preview.winfo_height() - 16)
            scale = min(width / frame.shape[1], height / frame.shape[0])
            frame = cv2.resize(frame, (max(1, int(frame.shape[1] * scale)), max(1, int(frame.shape[0] * scale))))
            self.preview_image = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
            self.preview.config(image=self.preview_image, text="")
        else:
            self.status.config(text="Görüntü alınamıyor. Demo ürünü seçin veya kod girin.", fg=ALERT)
        self.camera_after = self.root.after(80, self._camera_tick)

    def stop_camera(self):
        if self.camera_after is not None:
            self.root.after_cancel(self.camera_after)
            self.camera_after = None
        if self.capture is not None:
            self.capture.release()
            self.capture = None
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

        toolbar = tk.Frame(self.body, bg=BG)
        toolbar.pack(fill="x", padx=24, pady=(16, 10))
        self._button(toolbar, "← Yeni ürün okut", self.show_scan).pack(side="left")
        tk.Label(toolbar, text=f"PARTİ  {passport['lot_id']}", font=("DejaVu Sans", 13, "bold"),
                 fg=MUTED, bg=BG).pack(side="right")

        canvas = tk.Canvas(self.body, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        content = tk.Frame(canvas, bg=BG)
        window = canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
        canvas.bind("<MouseWheel>", lambda event: canvas.yview_scroll(-int(event.delta / 120), "units"))
        self._swipe_y = None
        canvas.bind("<ButtonPress-1>", lambda event: setattr(self, "_swipe_y", event.y))
        canvas.bind("<B1-Motion>", lambda event: self._swipe_scroll(canvas, event.y))

        tk.Label(content, text=product["name"], font=("DejaVu Sans", 28, "bold"),
                 fg=INK, bg=BG, anchor="w").pack(fill="x", padx=24, pady=(6, 12))
        facts = tk.Frame(content, bg=BG)
        facts.pack(fill="x", padx=24)
        facts.grid_columnconfigure(0, weight=1)
        facts.grid_columnconfigure(1, weight=1)
        ingredients = self._section(facts, "İçerik ve uyarılar", 0)
        self._line(ingredients, ", ".join(product["ingredients"]))
        warning_text = {"gluten": "Gluten içerir (buğday)", "süt": "Süt içerir", "fındık": "Fındık içerir",
                        "bilgi_yetersiz": "Çapraz temas bilgisi eksik; güvenli olduğu söylenemez."}
        for warning in product["warnings"]:
            self._line(ingredients, "⚠  " + warning_text.get(warning, warning), color=ALERT)
        self._line(ingredients, f"Karbonhidrat: 100 g'da {product['carbs_per_100g']} g; 30 g porsiyonda {product['carbs_per_serving_g']} g.")
        self._line(ingredients, "Bu bilgi kişisel sağlık önerisi değildir.", color=MUTED)

        state = self._section(facts, "Kayıt durumu", 1)
        self._line(state, "Veriler ve kuruluşlar hayalîdir.")
        self._line(state, "Blockchain: henüz entegre edilmedi", color=MUTED)
        self._line(state, "GraphRAG: henüz entegre edilmedi", color=MUTED)

        history = tk.Frame(content, bg=WHITE, padx=18, pady=14)
        history.pack(fill="x", padx=24, pady=16)
        tk.Label(history, text="Üretim ve taşıma geçmişi", font=("DejaVu Sans", 18, "bold"),
                 fg=INK, bg=WHITE, anchor="w").pack(fill="x", pady=(0, 8))
        type_names = {"farm": "Tarla", "facility": "Tesis", "ingredient_lot": "Hammadde partisi",
                      "production": "Üretim", "finished_lot": "Ürün partisi", "transport": "Taşıma", "market": "Market"}
        for node in passport["history"]:
            self._line(history, f"{type_names.get(node['type'], node['type'])}  ·  {node['label']}  [{node['id']}]")
        sources = tk.Frame(content, bg=WHITE, padx=18, pady=14)
        sources.pack(fill="x", padx=24, pady=(0, 22))
        tk.Label(sources, text="Kaynak kayıtları", font=("DejaVu Sans", 18, "bold"),
                 fg=INK, bg=WHITE, anchor="w").pack(fill="x", pady=(0, 8))
        for evidence in passport["evidence"]:
            self._line(sources, f"{evidence['id']} · {evidence['title']}")
            self._line(sources, evidence["body"], color=MUTED)

    def _section(self, parent, title: str, column: int):
        frame = tk.Frame(parent, bg=WHITE, padx=18, pady=14)
        frame.grid(row=0, column=column, sticky="nsew", padx=(0, 8) if column == 0 else (8, 0))
        tk.Label(frame, text=title, font=("DejaVu Sans", 18, "bold"), fg=INK,
                 bg=WHITE, anchor="w").pack(fill="x", pady=(0, 8))
        return frame

    def _line(self, parent, text: str, color: str = INK):
        tk.Label(parent, text=text, font=("DejaVu Sans", 13), fg=color, bg=WHITE,
                 anchor="w", justify="left", wraplength=460).pack(fill="x", pady=3)

    def _swipe_scroll(self, canvas, y: int):
        if self._swipe_y is not None:
            canvas.yview_scroll(int((self._swipe_y - y) / 20), "units")
        self._swipe_y = y

    def close(self):
        self.stop_camera()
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
