from customtkinter import *
from PIL import Image
from main import MainWindow

class AuthWindow(CTk):
    def __init__(self):
        super().__init__()

        self.title("Logika project")
        self.geometry('700x400')
        self.resizable(False, False)
        self.left_frame = CTkFrame(self)
        self.left_frame.pack(side="left", fill='both')

        img = Image.open('bg.png')
        ctk_img = CTkImage(img, size=(450, 400))

        self.image_label = CTkLabel(
            self.left_frame,
            image=ctk_img,
            text="Welcome",
            font=("Helvetica", 60, "bold")
        )

        self.image_label.pack()

        main_font = ("Helvetica", 20, "bold")

        self.right_frame = CTkFrame(
            self,
            fg_color='white',
            corner_radius=0
        )
        self.right_frame.pack(side='right', fill='both', expand=True)

        CTkLabel(
            self.right_frame,
            text="LogiTalk",
            font=main_font,
            text_color="#6753cc"
        ).pack(pady=60)

        self.name_entry = CTkEntry(
            self.right_frame,
            placeholder_text="Імʼя",
            height=45,
            font=main_font,
            corner_radius=25,
            fg_color="#eae6ff",
            border_color="#eae6ff",
            text_color="#6753cc",
            placeholder_text_color="#6753cc"
        )
        self.name_entry.pack(fill="x", padx=10, pady=5)

        self.server_entry = CTkEntry(
                    self.right_frame,
                    placeholder_text="Сервер",
                    height=45,
                    font=main_font,
                    corner_radius=25,
                    fg_color="#eae6ff",
                    border_color="#eae6ff",
                    text_color="#6753cc",
                    placeholder_text_color="#6753cc"
                )
        self.server_entry.pack(fill="x", padx=10, pady=5)

        self.port_entry = CTkEntry(
                    self.right_frame,
                    placeholder_text="Порт",
                    height=45,
                    font=main_font,
                    corner_radius=25,
                    fg_color="#eae6ff",
                    border_color="#eae6ff",
                    text_color="#6753cc",
                    placeholder_text_color="#6753cc"
                )
        self.port_entry.pack(fill="x", padx=10, pady=5)


        self.connect_button = CTkButton(
            self.right_frame,
            text="Увійти",
            height=45,
            corner_radius=25,
            font=main_font,
            text_color="white",
            fg_color="#330fe4",
            command=self.connect
        )
        self.connect_button.pack(fill="x", padx=50, pady=5)

    def connect(self):
        username = self.name_entry.get()
        server = self.server_entry.get()
        port = self.port_entry.get()
        if not username or not server or not port:
            CTkLabel(
                self.right_frame,
                text="Всі поля повинні бути заповнені",
                text_color="red",
                font=("Helvetica", 12, "bold")
            ).pack()
            return
        self.destroy()
        window = MainWindow(username, server, port)
        window.mainloop()

window = AuthWindow()
window.mainloop()
