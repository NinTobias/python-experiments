"""Autoclicker toggled by a hotkey.

    python hotkey_autoclicker.py

Press  +  to start/stop clicking, and  -  to quit.
"""
import threading
import time

from pynput.keyboard import KeyCode, Listener
from pynput.mouse import Button, Controller

CLICKS_PER_SECOND = 60
BUTTON = Button.left
START_STOP_KEY = KeyCode(char="+")
EXIT_KEY = KeyCode(char="-")


class ClickMouse(threading.Thread):
    def __init__(self, delay: float, button: Button):
        super().__init__(daemon=True)
        self.delay = delay
        self.button = button
        self.running = False
        self.program_running = True
        self.mouse = Controller()

    def start_clicking(self) -> None:
        self.running = True

    def stop_clicking(self) -> None:
        self.running = False

    def exit(self) -> None:
        self.stop_clicking()
        self.program_running = False

    def run(self) -> None:
        while self.program_running:
            while self.running:
                self.mouse.click(self.button)
                time.sleep(self.delay)
            time.sleep(0.1)


def main() -> None:
    clicker = ClickMouse(1 / CLICKS_PER_SECOND, BUTTON)
    clicker.start()

    def on_press(key):
        if key == START_STOP_KEY:
            if clicker.running:
                clicker.stop_clicking()
            else:
                clicker.start_clicking()
        elif key == EXIT_KEY:
            clicker.exit()
            return False  # stops the listener

    with Listener(on_press=on_press) as listener:
        listener.join()


if __name__ == "__main__":
    main()
