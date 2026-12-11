from customtkinter import *
from PIL import *
import threading, socket, base64, io
from tkinter import filedialog

class MainWindow(CTk):
    def __init__ (self, username, server, port):
        super().__init__()
        self.geometry("500x400")
        self.username = username

        self.chat_field = CTkScrollableFrame(self)
        self.chat_field.place(x = 0, y = 0)

        self.message_entry = CTkEntry(
            self, placeholder_text="Введіть повідомлення", height=40
        )
        self.message_entry.place(x = 0, y = 0)

        self.send_message = CTkButton(
            self, text=">", width =50, height=40, command=self.send_msg
        )
        self.send_message.place(x = 0, y = 0)

        self.send_image = CTkButton(
            self, text="📁", width =50, height=40, command=self.open_img
        )
        self.send_image.place(x = 0, y = 0)
        self.adaptive_ui()


        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((str(server), int(port)))
            hello = (
                f"TEXT@{self.username}@[SYSTEM] {self.username} підключився до чату"
            )
            self.socket.sendall(hello.encode("utf-8"))
            threading.Thread(target=self.receive_message, daemon=True).start()
        except Exception as e:
            self.add_message(f"Не вдалось підключитись до сервера: {e}")

# send_msg, open_img, receive_message, add_message
    
    def adaptive_ui(self):
        self.send_message.place(
            x=self.winfo_width() - 50, y=self.winfo_height() - 40
        )
        self.send_image.place(
            x=self.winfo_width() - 105, y=self.winfo_height() - 40
        )
        self.message_entry.place(
            x = 0, y = self.winfo_height() - 40
        )
        self.message_entry.configure(
            width = self.winfo_width() - 110
        )
        self.chat_field.configure(
            width = self.winfo_width() - 20,
            height = self.winfo_height() - 55
        )

    def add_message(self, message, img=None):
        message_frame = CTkFrame(self.chat_field, fg="#636363")
        message_frame.pack(pady = 5, anchor="w")
        wrap = self.winfo_width() - 40
        if not img:
            CTkLabel(
                message_frame,
                text=message,
                wraplength=wrap,
                justify="left",
                text_color="white"
            ).pack(padx = 10, pady = 5)
        else:
            CTkLabel(
                message_frame,
                text=message,
                wraplength=wrap,
                justify="left",
                image=img,
                compound="top",
                text_color="white"
            ).pack(padx = 10, pady = 5)