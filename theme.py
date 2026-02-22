
class Theme:
    def __init__(self, mode: str):
        self.set(mode)

    def set(self, mode: str):
        self.mode = mode
        if mode == "dark":
            self.app_bg = "#0b1220"
            self.card_bg = "#0f1a2b"
            self.header_bg = "#4f46e5"
            self.text = "#e5e7eb"
            self.subtext = "#aab2c0"
            self.border = "#1f2a3a"
            self.button_bg = "#4f46e5"
            self.button_fg = "#ffffff"
            self.button_hover = "#4338ca"
            self.ghost_bg = "#132033"
        else:
            self.app_bg = "#eef2f7"
            self.card_bg = "#ffffff"
            self.header_bg = "#4f46e5"
            self.text = "#111827"
            self.subtext = "#6b7280"
            self.border = "#e5e7eb"
            self.button_bg = "#4f46e5"
            self.button_fg = "#ffffff"
            self.button_hover = "#4338ca"
            self.ghost_bg = "#f3f4f6"
