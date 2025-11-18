import subprocess
import threading
import re
import socket
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.uix.image import Image


IP_REGEX = re.compile(r"(\d{1,3}(?:\.\d{1,3}){3})")
PING_REGEX = re.compile(r"(\d+\.?\d*)\s*ms|time[=<]?(.*?)(?:ms|$)")


# کارت گرافیکی با آیکون در کنار
class Card(BoxLayout):
    def __init__(self, title, subtitle, color=(0.2, 0.6, 0.9, 0.3),
                 icon="router.png", **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint_y = None
        self.height = 110
        self.padding = 10
        self.spacing = 10

        # پس‌زمینه
        with self.canvas.before:
            Color(*color)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self.update_bg, size=self.update_bg)

        # آیکون سمت چپ
        img = Image(source=icon, size_hint=(None, 1), width=80)
        self.add_widget(img)

        # جعبه متنی در سمت راست
        text_box = BoxLayout(orientation="vertical", spacing=5)
        text_box.add_widget(Label(text=f"[b]{title}[/b]", markup=True, font_size=18))
        text_box.add_widget(Label(text=subtitle, font_size=16))
        self.add_widget(text_box)

    def update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size


class TracerouteApp(App):

    def add_card(self, title, subtitle,
                 color=(0.2, 0.6, 0.9, 0.3),
                 icon="router.png"):
        card = Card(title, subtitle, color, icon)
        self.hops_layout.add_widget(card)

    # گرفتن پینگ هر آی‌پی
    def get_ping(self, ip):
        try:
            if subprocess.os.name == "nt":
                cmd = ["ping", "-n", "1", ip]
            else:
                cmd = ["ping", "-c", "1", ip]

            result = subprocess.run(cmd, capture_output=True, text=True)
            match = PING_REGEX.search(result.stdout)
            if match:
                ms = match.group(1) or match.group(2)
                return ms.strip()
        except:
            pass
        return "N/A"

    # اطلاعات مقصد
    def show_target_info(self, target):
        try:
            ip = socket.gethostbyname(target)
            ping = self.get_ping(ip)
            host = socket.getfqdn(ip)

            subtitle = f"IP: {ip}\nPing: {ping} ms\nHostname: {host}"

            Clock.schedule_once(
                lambda dt: self.add_card(
                    "Target Information",
                    subtitle,
                    color=(0.1, 0.8, 0.1, 0.3),
                    icon="target.png"
                )
            )

        except:
            pass

    # اجرای traceroute
    def run_traceroute_thread(self, target):
        self.show_target_info(target)

        try:
            if subprocess.os.name == "nt":
                cmd = ["tracert", target]
            else:
                cmd = ["traceroute", "-n", target]

            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )

            hop = 1

            for line in process.stdout:
                line = line.strip()
                match = IP_REGEX.search(line)
                if not match:
                    continue

                ip = match.group(1)
                ping = self.get_ping(ip)

                subtitle = f"IP: {ip}\nPing: {ping} ms"

                Clock.schedule_once(
                    lambda dt, h=hop, st=subtitle:
                    self.add_card(f"Hop {h}", st, icon="router.png")
                )
                hop += 1

        except Exception as e:
            print("Error:", e)

    def start_traceroute(self, instance):
        target = self.input.text.strip()
        if not target:
            return

        self.hops_layout.clear_widgets()

        thread = threading.Thread(target=self.run_traceroute_thread, args=(target,))
        thread.start()

    def build(self):
        self.icon = "target.png"  # آیکون برنامه

        layout = BoxLayout(orientation="vertical", padding=10, spacing=10)

        self.input = TextInput(
            hint_text="enter the address", size_hint=(1, 0.1), multiline=False
        )
        layout.add_widget(self.input)

        btn = Button(
            text="Traceroute + Ping", size_hint=(1, 0.1), on_press=self.start_traceroute
        )
        layout.add_widget(btn)

        scroll = ScrollView(size_hint=(1, 0.8))
        self.hops_layout = GridLayout(cols=1, spacing=10, size_hint_y=None, padding=10)
        self.hops_layout.bind(minimum_height=lambda inst, val:
                              setattr(self.hops_layout, "height", val))

        scroll.add_widget(self.hops_layout)
        layout.add_widget(scroll)

        return layout


if __name__ == "__main__":
    TracerouteApp().run()
