from customtkinter import *
from PIL import Image, ImageDraw, ImageFont
import threading, socket, base64, io
from tkinter import filedialog


class MainWindow(CTk):
    AVATAR_COLORS = [
        "#e57373", "#f06292", "#ba68c8", "#9575cd", "#7986cb",
        "#64b5f6", "#4fc3f7", "#4dd0e1", "#4db6ac", "#81c784",
        "#aed581", "#ffb74d", "#ff8a65", "#a1887f",
    ]
    MAX_IMAGES = 5
    PREVIEW_THUMB = 80
    CHAT_THUMB = 200
    AVATAR_SIZE = 36          # розмір аватара в чаті (квадрат)
    TOP_AVATAR_SIZE = 28      # розмір аватара в топ-панелі

    OWN_BUBBLE_COLOR = "#2b5278"
    OTHER_BUBBLE_COLOR = "#636363"

    def __init__(self, username, server, port):
        super().__init__()
        self.geometry("500x560")
        self.title(f"Чат — {username}")
        self.username = username
        self._images = []
        self.pending_images = []

        # ---- профілі ----
        # profiles: username -> {"nick": str, "avatar_b64": str|None}
        self.my_profile = {"nick": username, "avatar_b64": None}
        self.profiles = {username: self.my_profile}   # той самий обʼєкт!

        # ---------- СІТКА ----------
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=0)
        self.grid_rowconfigure(0, weight=0)   # top panel
        self.grid_rowconfigure(1, weight=1)   # чат

        # ---------- ТОП ПАНЕЛЬ ----------
        self.top_panel = CTkFrame(self, fg_color="#2a2a2a", corner_radius=0)
        self.top_panel.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.top_panel.grid_columnconfigure(0, weight=1)
        self.top_panel.grid_columnconfigure(1, weight=0)

        left = CTkFrame(self.top_panel, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w", padx=8, pady=6)

        self.my_avatar_label = CTkLabel(left, text="")
        self.my_avatar_label.pack(side="left")

        self.my_nick_label = CTkLabel(
            left, text=username, font=("", 13, "bold")
        )
        self.my_nick_label.pack(side="left", padx=(8, 0))

        self.settings_btn = CTkButton(
            self.top_panel, text="⚙️", width=40, height=32,
            fg_color="transparent", hover_color="#3a3a3a",
            font=("", 18),
            command=self._open_settings,
        )
        self.settings_btn.grid(row=0, column=1, padx=5, pady=4)

        # ---------- ЧАТ ----------
        self.chat_field = CTkScrollableFrame(self)
        self.chat_field.grid(
            row=1, column=0, columnspan=3,
            sticky="nsew", padx=5, pady=(5, 5)
        )

        # ---------- ПРЕВʼЮ (row 2, приховане спочатку) ----------
        self.preview_frame = CTkFrame(self, fg_color="#2a2a2a", corner_radius=8)

        # ---------- ПОЛЕ ВВОДУ (row 3) ----------
        self.message_entry = CTkEntry(
            self, placeholder_text="Введіть повідомлення", height=40
        )
        self.message_entry.grid(
            row=3, column=0, sticky="ew", padx=(5, 5), pady=(0, 5)
        )
        self.message_entry.bind("<Return>", lambda e: self.send_msg())

        self.send_image = CTkButton(
            self, text="📁", width=50, height=40, command=self.open_img
        )
        self.send_image.grid(row=3, column=1, padx=(0, 5), pady=(0, 5))

        self.send_message = CTkButton(
            self, text=">", width=50, height=40, command=self.send_msg
        )
        self.send_message.grid(row=3, column=2, padx=(0, 5), pady=(0, 5))

        # ---------- МЕРЕЖА ----------
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((str(server), int(port)))

            hello = f"TEXT@[SYSTEM]@{self.username} підключився до чату\n"
            self.socket.sendall(hello.encode("utf-8"))
            self.add_message(
                "[SYSTEM]", f"{self.username} підключився до чату"
            )
            self._send_profile()   # повідомляємо свій профіль

            threading.Thread(
                target=self.receive_message, daemon=True
            ).start()
        except Exception as e:
            self.add_message("[SYSTEM]", f"Не вдалось підключитись: {e}")

        self._update_my_profile_display()

    # ================== АВАТАРИ ==================
    def _get_font(self, size):
        for name in (
            "arialbd.ttf", "arial.ttf",
            "DejaVuSans-Bold.ttf", "DejaVuSans.ttf",
        ):
            try:
                return ImageFont.truetype(name, int(size * 0.55))
            except Exception:
                pass
        return ImageFont.load_default()

    def _make_avatar_image(self, username, size=36, profile=None):
        """
        Завжди ідеально круглий CTkImage:
        - є avatar_b64 → квадратна обрізка + кругла маска
        - немає → кольорове коло + перша літера ніка
        """
        if profile is None:
            profile = self._get_profile(username)

        if profile.get("avatar_b64"):
            try:
                raw = base64.b64decode(profile["avatar_b64"])
                img = Image.open(io.BytesIO(raw)).convert("RGBA")
                w, h = img.size
                side = min(w, h)
                left = (w - side) // 2
                top = (h - side) // 2
                img = img.crop((left, top, left + side, top + side))
                img = img.resize((size, size), Image.LANCZOS)

                mask = Image.new("L", (size, size), 0)
                ImageDraw.Draw(mask).ellipse(
                    (0, 0, size - 1, size - 1), fill=255
                )
                img.putalpha(mask)
            except Exception:
                img = self._letter_avatar(username, profile, size)
        else:
            img = self._letter_avatar(username, profile, size)

        return CTkImage(
            light_image=img, dark_image=img, size=(size, size)
        )

    def _letter_avatar(self, username, profile, size):
        color = self._color_for(username)
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse((0, 0, size - 1, size - 1), fill=color)

        nick = profile.get("nick") or username
        letter = self._avatar_letter(nick)
        font = self._get_font(size)
        try:
            draw.text(
                (size // 2, size // 2), letter,
                fill="white", font=font, anchor="mm"
            )
        except Exception:
            draw.text((size // 4, size // 4), letter, fill="white")
        return img

    # ================== ПРОФІЛЬ ==================
    def _get_profile(self, username):
        p = self.profiles.get(username)
        if p is None:
            return {"nick": username, "avatar_b64": None}
        return p

    def _send_profile(self):
        try:
            payload = (
                f"{self.my_profile['nick']}|"
                f"{self.my_profile.get('avatar_b64') or ''}"
            )
            self.socket.sendall(
                f"PROFILE@{self.username}@{payload}\n".encode("utf-8")
            )
        except Exception as e:
            self.add_message(
                "[SYSTEM]", f"Помилка відправки профілю: {e}"
            )

    def _update_my_profile_display(self):
        size = self.TOP_AVATAR_SIZE
        img = self._make_avatar_image(
            self.username, size, profile=self.my_profile
        )
        self.my_avatar_label.configure(image=img, text="")
        self.my_avatar_label._img = img   # тримаємо ref
        self.my_nick_label.configure(text=self.my_profile["nick"])

    def _open_settings(self):
        win = CTkToplevel(self)
        win.title("Налаштування")
        win.geometry("360x340")
        win.transient(self)
        win.grab_set()

        pending = {
            "avatar_b64": self.my_profile.get("avatar_b64"),
        }

        CTkLabel(win, text="Нікнейм:").pack(anchor="w", padx=20, pady=(20, 5))
        nick_entry = CTkEntry(win, width=320)
        nick_entry.insert(0, self.my_profile["nick"])
        nick_entry.pack(padx=20)

        CTkLabel(win, text="Аватар:").pack(anchor="w", padx=20, pady=(15, 5))

        avatar_holder = CTkFrame(win, fg_color="transparent")
        avatar_holder.pack(padx=20, pady=(0, 10), anchor="w")

        def refresh_preview():
            for w in avatar_holder.winfo_children():
                w.destroy()
            temp_profile = {
                "nick": nick_entry.get().strip() or self.username,
                "avatar_b64": pending["avatar_b64"],
            }
            img = self._make_avatar_image(
                self.username, 64, profile=temp_profile
            )
            CTkLabel(avatar_holder, image=img, text="").pack()
            avatar_holder._img = img

        refresh_preview()
        nick_entry.bind("<KeyRelease>", lambda e: refresh_preview())

        def pick_avatar():
            path = filedialog.askopenfilename(
                filetypes=[
                    ("Зображення", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                    ("Усі файли", "*.*"),
                ]
            )
            if not path:
                return
            try:
                with open(path, "rb") as f:
                    pending["avatar_b64"] = base64.b64encode(
                        f.read()
                    ).decode("ascii")
                refresh_preview()
            except Exception as e:
                self.add_message("[SYSTEM]", f"Помилка вибору: {e}")

        CTkButton(
            win, text="Вибрати файл", command=pick_avatar, width=140
        ).pack(padx=20, pady=(0, 15), anchor="w")

        def save():
            new_nick = nick_entry.get().strip() or self.username
            self.my_profile["nick"] = new_nick
            self.my_profile["avatar_b64"] = pending["avatar_b64"]
            # profiles[self.username] IS self.my_profile — вже оновлено
            self._send_profile()
            self._update_my_profile_display()
            win.destroy()

        btn_row = CTkFrame(win, fg_color="transparent")
        btn_row.pack(padx=20, pady=10, anchor="w")
        CTkButton(btn_row, text="Зберегти", command=save, width=100).pack(
            side="left", padx=(0, 10)
        )
        CTkButton(
            btn_row, text="Скасувати", command=win.destroy,
            fg_color="gray", width=100
        ).pack(side="left")

    # ================== ПРЕВʼЮ ЗОБРАЖЕНЬ ==================
    def _refresh_preview(self):
        for w in self.preview_frame.winfo_children():
            w.destroy()

        if not self.pending_images:
            self.preview_frame.grid_forget()
            return

        for idx, item in enumerate(self.pending_images):
            item_frame = CTkFrame(self.preview_frame, fg_color="#1a1a1a")
            item_frame.pack(side="left", padx=2, pady=2)

            CTkLabel(item_frame, image=item["ctk"], text="").pack(
                padx=2, pady=2
            )

            rm_btn = CTkButton(
                item_frame, text="✕", width=20, height=20, corner_radius=10,
                fg_color="#c62828", hover_color="#8e0000",
                text_color="white", font=("", 10, "bold"),
                command=lambda i=idx: self._remove_pending(i),
            )
            rm_btn.place(x=0, y=0, anchor="nw")
            rm_btn.lift()

        self.preview_frame.grid(
            row=2, column=0, columnspan=3,
            sticky="w", padx=5, pady=(0, 5)
        )

    def _remove_pending(self, idx):
        if 0 <= idx < len(self.pending_images):
            self.pending_images.pop(idx)
        self._refresh_preview()

    def _clear_preview(self):
        self.pending_images = []
        self._refresh_preview()

    # ================== ВІДПРАВКА ==================
    def send_msg(self):
        text = self.message_entry.get().strip()
        if not text and not self.pending_images:
            return

        if self.pending_images:
            n = len(self.pending_images)
            b64_joined = "|".join(
                item["b64"] for item in self.pending_images
            )
            payload = f"{n}|{b64_joined}|{text}"
            try:
                self.socket.sendall(
                    f"MIX@{self.username}@{payload}\n".encode("utf-8")
                )
                images_for_display = [
                    (Image.open(io.BytesIO(item["raw"])), item["raw"])
                    for item in self.pending_images
                ]
                self.add_message(
                    self.username, text, images=images_for_display
                )
                self._clear_preview()
            except Exception as e:
                self.add_message("[SYSTEM]", f"Помилка відправки: {e}")
        else:
            try:
                self.socket.sendall(
                    f"TEXT@{self.username}@{text}\n".encode("utf-8")
                )
                self.add_message(self.username, text)
            except Exception as e:
                self.add_message("[SYSTEM]", f"Помилка відправки: {e}")

        self.message_entry.delete(0, "end")

    def open_img(self):
        paths = filedialog.askopenfilenames(
            filetypes=[
                ("Зображення", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                ("Усі файли", "*.*"),
            ]
        )
        if not paths:
            return

        for path in paths:
            if len(self.pending_images) >= self.MAX_IMAGES:
                self.add_message(
                    "[SYSTEM]",
                    f"Максимум {self.MAX_IMAGES} зображень на повідомлення"
                )
                break
            try:
                with open(path, "rb") as f:
                    raw = f.read()
                b64 = base64.b64encode(raw).decode("ascii")

                pil_img = Image.open(io.BytesIO(raw))
                thumb = pil_img.copy()
                thumb.thumbnail((self.PREVIEW_THUMB, self.PREVIEW_THUMB))
                ctk_img = CTkImage(
                    light_image=thumb, dark_image=thumb, size=thumb.size
                )
                self.pending_images.append({
                    "b64": b64, "ctk": ctk_img, "raw": raw,
                })
            except Exception as e:
                self.add_message("[SYSTEM]", f"Помилка вибору: {e}")

        self._refresh_preview()

    # ================== ОТРИМАННЯ ==================
    def receive_message(self):
        f = self.socket.makefile("r", encoding="utf-8", errors="ignore")
        try:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                self.after(0, self._handle_incoming, line)
        except Exception as e:
            self.after(0, lambda e=e: self.add_message(
                "[SYSTEM]", f"Помилка: {e}"
            ))

    def _handle_incoming(self, raw):
        parts = raw.split("@", 2)
        if len(parts) < 3:
            return
        kind, sender, payload = parts

        # PROFILE — обробляємо ПЕРЕД фільтром "своїх" повідомлень,
        # бо це не повідомлення, а оновлення профілю
        if kind == "PROFILE":
            if sender == self.username:
                return  # ігнор власного еха
            if "|" in payload:
                nick, avatar_b64 = payload.split("|", 1)
            else:
                nick, avatar_b64 = payload, ""
            self.profiles[sender] = {
                "nick": nick or sender,
                "avatar_b64": avatar_b64 or None,
            }
            return

        if sender == self.username:
            return

        if kind == "TEXT":
            # Новий юзер підключився → шлемо йому свій профіль
            if sender == "[SYSTEM]" and "підключився" in payload:
                self._send_profile()
            self.add_message(sender, payload)

        elif kind == "IMG":
            try:
                raw_img = base64.b64decode(payload)
                pil_img = Image.open(io.BytesIO(raw_img))
                self.add_message(sender, "", images=[(pil_img, raw_img)])
            except Exception as e:
                self.add_message("[SYSTEM]", f"Помилка зображення: {e}")

        elif kind == "MIX":
            try:
                first_pipe = payload.find("|")
                n = int(payload[:first_pipe])
                rest = payload[first_pipe + 1:]
                pieces = rest.split("|", n)
                if len(pieces) < n + 1:
                    return
                b64_list = pieces[:n]
                text = pieces[n]

                images = []
                for b64 in b64_list:
                    raw_img = base64.b64decode(b64)
                    pil_img = Image.open(io.BytesIO(raw_img))
                    images.append((pil_img, raw_img))
                self.add_message(sender, text, images=images)
            except Exception as e:
                self.add_message("[SYSTEM]", f"Помилка зображення: {e}")

    # ================== ПОВНОЕКРАННИЙ ПЕРЕГЛЯД ==================
    def _open_image_viewer(self, raw_bytes):
        win = CTkToplevel(self)
        win.title("Перегляд зображення")

        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        win.geometry(f"{sw}x{sh}+0+0")
        win.attributes("-topmost", True)

        try:
            pil_img = Image.open(io.BytesIO(raw_bytes))
        except Exception as e:
            win.destroy()
            self.add_message("[SYSTEM]", f"Не вдалось відкрити: {e}")
            return

        pil_img.thumbnail((sw - 40, sh - 40))
        ctk_img = CTkImage(
            light_image=pil_img, dark_image=pil_img, size=pil_img.size
        )

        label = CTkLabel(win, image=ctk_img, text="")
        label.pack(expand=True, fill="both")

        win._ctk_img = ctk_img
        win._label = label

        win.bind("<Escape>", lambda e: win.destroy())
        win.bind("<Button-1>", lambda e: win.destroy())
        label.bind("<Button-1>", lambda e: win.destroy())

        win.after(50, lambda: self._try_fullscreen(win))
        win.focus_force()
        win.lift()

    @staticmethod
    def _try_fullscreen(win):
        try:
            win.attributes("-fullscreen", True)
        except Exception:
            pass

    # ================== КОЛІР / ЛІТЕРА ==================
    def _color_for(self, name):
        if not name:
            return self.AVATAR_COLORS[0]
        idx = sum(ord(c) for c in name) % len(self.AVATAR_COLORS)
        return self.AVATAR_COLORS[idx]

    def _avatar_letter(self, name):
        clean = name.strip("[] ").strip() if name else ""
        return clean[0].upper() if clean else "?"

    # ================== ДОДАВАННЯ ПОВІДОМЛЕННЯ ==================
    def add_message(self, sender, message, images=None):
        is_own = sender == self.username
        profile = self._get_profile(sender)
        display_nick = profile["nick"]

        row = CTkFrame(self.chat_field, fg_color="transparent")
        row.pack(fill="x", padx=5, pady=5)

        # ─── АВАТАР: завжди ідеально круглий (PIL) ───
        avatar_img = self._make_avatar_image(sender, self.AVATAR_SIZE)
        self._images.append(avatar_img)          # keep ref
        avatar = CTkLabel(row, image=avatar_img, text="")

        bubble_color = (
            self.OWN_BUBBLE_COLOR if is_own else self.OTHER_BUBBLE_COLOR
        )
        content = CTkFrame(row, fg_color=bubble_color, corner_radius=8)

        if is_own:
            avatar.pack(side="right", anchor="n")
            content.pack(side="right", padx=(0, 10), anchor="n")
        else:
            avatar.pack(side="left", padx=(0, 10), anchor="n")
            content.pack(side="left", anchor="n")

        CTkLabel(
            content, text=display_nick,
            font=("", 12, "bold"),
            text_color="#a8d5ff" if is_own else "#8ab4f8",
        ).pack(anchor="w", padx=10, pady=(5, 0))

        # ─── зображення ───
        if images:
            for i, (pil_img, raw_bytes) in enumerate(images):
                thumb = pil_img.copy()
                thumb.thumbnail((self.CHAT_THUMB, self.CHAT_THUMB))
                ctk_img = CTkImage(
                    light_image=thumb, dark_image=thumb, size=thumb.size
                )
                self._images.append(ctk_img)

                is_last_without_text = (
                    i == len(images) - 1 and not message
                )
                pady = (2, 5) if is_last_without_text else (2, 2)

                img_label = CTkLabel(
                    content, image=ctk_img, text="", cursor="hand2"
                )
                img_label.pack(anchor="w", padx=10, pady=pady)
                img_label.bind(
                    "<Button-1>",
                    lambda e, b=raw_bytes: self._open_image_viewer(b)
                )

        # ─── текст ───
        if message:
            chat_w = self.chat_field.winfo_width()
            wrap = max(chat_w - 130, 200)
            CTkLabel(
                content, text=message,
                justify="left", wraplength=wrap, text_color="white",
            ).pack(anchor="w", padx=10, pady=(2, 5))

        self.chat_field.update_idletasks()
        try:
            self.chat_field._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass