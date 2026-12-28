"""App-owned prompts whose controls follow the selected language."""

from tkinter import simpledialog

import customtkinter as ctk


class Prompt(simpledialog.Dialog):
    def __init__(self, owner, title, message, *, initial=None):
        self.translate = owner.tr
        self.message = message
        self.initial = initial
        self.entry = None
        super().__init__(owner, title)

    def body(self, master):
        panel = ctk.CTkFrame(master, corner_radius=8)
        panel.pack(fill="both", expand=True, padx=9, pady=(9, 0))
        ctk.CTkLabel(panel, text=self.message, wraplength=295, justify="left").pack(
            fill="x", padx=14, pady=(12, 8)
        )
        if self.initial is not None:
            self.entry = ctk.CTkEntry(panel, width=295)
            self.entry.pack(padx=14, pady=(0, 12), fill="x")
            self.entry.insert(0, self.initial)
            self.entry.select_range(0, "end")
        return self.entry

    def buttonbox(self):
        panel = ctk.CTkFrame(self, corner_radius=8)
        panel.pack(fill="x", padx=14, pady=(5, 14))
        for label, command in (("Cancel", self.cancel), ("Confirm", self.ok)):
            button = ctk.CTkButton(panel, text=self.translate(label), command=command, width=90)
            button.pack(side="right", padx=5, pady=8)
            button._canvas.configure(takefocus=1)
            button._canvas.bind("<space>", lambda event, act=command: self._activate(event, act))
            button._canvas.bind("<Return>", lambda event, act=command: self._activate(event, act))
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)

    @staticmethod
    def _activate(event, command):
        command(event)
        return "break"

    def apply(self):
        self.result = True if self.entry is None else self.entry.get()
