# Moeinit Calculator

import sys
import ast
import math
import operator
import tkinter as tk
from pathlib import Path

if getattr(sys, "frozen", False):
    HERE = Path(sys._MEIPASS)
else:
    HERE = Path(__file__).resolve().parent

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
          ast.Div: operator.truediv, ast.Pow: operator.pow}
FUNCTIONS = {"sqrt": math.sqrt, "abs": abs, "sin": lambda x: math.sin(math.radians(x)),
             "cos": lambda x: math.cos(math.radians(x)),
             "tan": lambda x: math.tan(math.radians(x)), "log": math.log10,
             "pct": lambda x: x / 100}


def calculate(expression):
    """Evaluate only numeric arithmetic and the explicitly supported functions."""
    if len(expression) > 500:
        raise ValueError("Expression too long")
    tree = ast.parse(expression, mode="eval")

    def visit(node, depth=0):
        if depth > 40:
            raise ValueError("Expression too deep")
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = float(node.value)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand, depth + 1)
            if isinstance(node.op, ast.USub):
                value = -value
        elif isinstance(node, ast.BinOp) and type(node.op) in BINARY:
            a, b = visit(node.left, depth + 1), visit(node.right, depth + 1)
            if isinstance(node.op, ast.Pow) and abs(b) > 1000:
                raise ValueError("Exponent too large")
            value = BINARY[type(node.op)](a, b)
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
              and node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords):
            value = FUNCTIONS[node.func.id](visit(node.args[0], depth + 1))
        else:
            raise ValueError("Invalid expression")
        if isinstance(value, complex) or not math.isfinite(value):
            raise ValueError("Invalid result")
        return value

    return visit(tree.body)


def format_number(value):
    return format(value, ".14g")


THEMES = {
    "dark": dict(bg="#101421", panel="#1a2133", screen="#131b2b", key="#263147",
                 hover="#34435d", text="#f1f5ff", muted="#97a8c6", accent="#7764f5",
                 accent_hover="#8e80ff", op="#263c57", optext="#83d8ff", danger="#492e40"),
    "light": dict(bg="#e8edf7", panel="#ffffff", screen="#f0f3fb", key="#e5eaf5",
                  hover="#d3ddf0", text="#202b46", muted="#647392", accent="#6252df",
                  accent_hover="#7869f0", op="#d8eaff", optext="#24558b", danger="#f9dce6"),
}


def rounded(canvas, x, y, w, h, radius, color, tag="shape"):
    r = min(radius, w / 2, h / 2)
    points = [x+r, y, x+w-r, y, x+w, y, x+w, y+r, x+w, y+h-r,
              x+w, y+h, x+w-r, y+h, x+r, y+h, x, y+h, x, y+h-r, x, y+r, x, y]
    return canvas.create_polygon(points, smooth=True, splinesteps=24,
                                 fill=color, outline="", tags=tag)


class Key(tk.Canvas):
    def __init__(self, parent, app, label, action, kind="key"):
        super().__init__(parent, highlightthickness=0, bd=0, cursor="hand2", height=49)
        self.app, self.label, self.action, self.kind = app, label, action, kind
        self.over = False
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", self.enter)
        self.bind("<Leave>", self.leave)
        self.bind("<Button-1>", lambda e: self.action())

    def enter(self, event):
        self.over = True
        self.draw()

    def leave(self, event):
        self.over = False
        self.draw()

    def draw(self):
        c = self.app.colors
        self.configure(bg=c["panel"])
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4:
            return
        base = c[self.kind]
        fill = c["accent_hover"] if self.over and self.kind == "accent" else c["hover"] if self.over else base
        fg = "#ffffff" if self.kind == "accent" else c["optext"] if self.kind == "op" else c["text"]
        rounded(self, 2, 3, w-4, h-4, 14, c["bg"])
        rounded(self, 2, 1, w-4, h-5, 14, fill)
        size = 17 if len(self.label) <= 3 else 13
        self.create_text(w/2, h/2-2, text=self.label, fill=fg,
                         font=("Segoe UI", size, "bold"))


class Calculator:
    def __init__(self, root):
        self.root = root
        self.theme = "dark"
        self.expression = ""
        self.finished = False
        self.error = False
        self.history = []
        self.keys = []
        root.title("Moeinit Calculator")
        root.geometry("480x720")
        root.minsize(390, 590)
        self.logo = None
        self.window_icon = None
        try:
            self.window_icon = tk.PhotoImage(
                file=str(HERE / "moeinit_calculator_icon.png"))
            root.iconphoto(True, self.window_icon)
        except tk.TclError:
            pass
        try:
            root.iconbitmap(str(HERE / "moeinit_calculator_icon.ico"))
        except tk.TclError:
            pass
        try:
            image = tk.PhotoImage(file=str(HERE / "moeinit.png"))
            factor = max(1, math.ceil(max(image.width(), image.height()) / 44))
            self.logo = image.subsample(factor)
        except tk.TclError:
            pass
        self.build()
        root.bind("<Key>", self.on_key)

    @property
    def colors(self):
        return THEMES[self.theme]

    def build(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.keys = []
        c = self.colors
        self.root.configure(bg=c["bg"])
        shell = tk.Frame(self.root, bg=c["bg"], padx=18, pady=16)
        shell.pack(fill="both", expand=True)
        header = tk.Frame(shell, bg=c["bg"])
        header.pack(fill="x", pady=(0, 14))
        if self.logo:
            tk.Label(header, image=self.logo, bg=c["bg"]).pack(
                side="left", padx=(0, 9))
        brand = tk.Frame(header, bg=c["bg"])
        brand.pack(side="left")
        tk.Label(brand, text="moeinit", font=("Segoe UI", 21, "bold"),
                 bg=c["bg"], fg=c["text"]).pack(anchor="w")
        tk.Label(brand, text="SCIENTIFIC CALCULATOR", font=("Segoe UI", 8, "bold"),
                 bg=c["bg"], fg=c["muted"]).pack(anchor="w")
        for label, action in [("☀ Light" if self.theme == "dark" else "☾ Dark", self.toggle_theme),
                              ("History", self.show_history)]:
            tk.Button(header, text=label, command=action, bg=c["panel"], fg=c["text"],
                      activebackground=c["hover"], activeforeground=c["text"],
                      relief="flat", bd=0, padx=8, pady=7, cursor="hand2",
                      font=("Segoe UI", 9)).pack(side="right", padx=(5, 0))

        screen = tk.Frame(shell, bg=c["screen"], padx=16, pady=12)
        screen.pack(fill="x", pady=(0, 12))
        tk.Label(screen, text="●  DEG  /  READY", bg=c["screen"], fg=c["muted"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.preview = tk.Label(screen, bg=c["screen"], fg=c["muted"],
                                font=("Segoe UI", 12), anchor="e")
        self.preview.pack(fill="x", pady=(7, 0))
        self.output = tk.Label(screen, bg=c["screen"], fg=c["text"],
                               font=("Segoe UI", 30, "bold"), anchor="e")
        self.output.pack(fill="x")
        grid = tk.Frame(shell, bg=c["panel"], padx=7, pady=7)
        grid.pack(fill="both", expand=True)
        rows = [
            [("√", "sqrt", "op"), ("|x|", "abs", "op"), ("sin", "sin", "op"),
             ("cos", "cos", "op"), ("tan", "tan", "op")],
            [("π", "pi", "op"), ("log", "log", "op"), ("x²", "square", "op"),
             ("xʸ", "**", "op"), ("%", "pct", "op")],
            [("AC", "clear", "danger"), ("⌫", "back", "key"),
             ("(", "(", "key"), (")", ")", "key"), ("÷", "/", "op")],
            [("7", "7", "key"), ("8", "8", "key"), ("9", "9", "key"),
             ("±", "sign", "key"), ("×", "*", "op")],
            [("4", "4", "key"), ("5", "5", "key"), ("6", "6", "key"),
             (".", ".", "key"), ("−", "-", "op")],
            [("1", "1", "key"), ("2", "2", "key"), ("3", "3", "key"),
             ("0", "0", "key"), ("+", "+", "op")],
        ]
        for col in range(5):
            grid.columnconfigure(col, weight=1, uniform="col")
        for row, items in enumerate(rows):
            grid.rowconfigure(row, weight=1, uniform="row")
            for col, (label, action, kind) in enumerate(items):
                key = Key(grid, self, label,
                          lambda a=action: self.press(a), kind)
                key.grid(row=row, column=col, sticky="nsew", padx=2, pady=2)
                self.keys.append(key)
        grid.rowconfigure(6, weight=1, uniform="row")
        equals = Key(grid, self, "=   Calculate",
                     lambda: self.press("="), "accent")
        equals.grid(row=6, column=0, columnspan=5,
                    sticky="nsew", padx=2, pady=2)
        tk.Label(shell, text="Keyboard enabled  •  Trigonometry in degrees",
                 bg=c["bg"], fg=c["muted"], font=("Segoe UI", 9)).pack(pady=(10, 0))
        self.refresh()

    def refresh(self):
        pretty = self.expression.replace(
            "**", "^").replace("*", "×").replace("/", "÷")
        for source, target in [("sqrt", "√"), ("abs", "abs"), ("pct", "%")]:
            pretty = pretty.replace(source, target)
        self.preview.configure(
            text=pretty[-55:] if not self.finished else self.last_expression[-55:])
        if self.error:
            self.output.configure(text="Error")
        elif self.finished:
            self.output.configure(text=self.expression)
        else:
            try:
                result = format_number(
                    calculate(self.expression)) if self.expression else "0"
            except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, TypeError):
                result = pretty[-24:] or "0"
            self.output.configure(text=result)

    def toggle_theme(self):
        self.theme = "light" if self.theme == "dark" else "dark"
        self.build()

    def press(self, action):
        if action == "clear":
            self.expression, self.finished, self.error = "", False, False
        elif action == "back":
            self.expression = self.expression[:-1]
            self.finished = self.error = False
        elif action == "=":
            if not self.expression:
                return
            try:
                result = format_number(calculate(self.expression))
                self.last_expression = self.expression + " ="
                self.history.append((self.expression, result))
                self.expression, self.finished, self.error = result, True, False
            except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, TypeError):
                self.error, self.finished = True, False
        else:
            if self.error or (self.finished and action not in ("+", "-", "*", "/", "**", "square", "pct", "sign", "sqrt", "abs", "sin", "cos", "tan", "log")):
                self.expression = ""
            self.finished = self.error = False
            if action in ("sqrt", "abs", "sin", "cos", "tan", "log", "pct", "square", "sign"):
                value = self.expression or "0"
                if action == "square":
                    self.expression = f"({value})**2"
                elif action == "sign":
                    self.expression = f"-({value})"
                else:
                    self.expression = f"{action}({value})"
            elif action == "pi":
                self.expression += "3.14"
            elif len(self.expression) < 480:
                self.expression += action
        self.refresh()

    def on_key(self, event):
        mapping = {"Return": "=", "KP_Enter": "=", "BackSpace": "back", "Escape": "clear",
                   "x": "*", "^": "**", "%": "pct"}
        action = mapping.get(event.keysym, event.char)
        if action in ("=", "back", "clear", "pct", "**") or (action and action in "0123456789.+-*/()"):
            self.press(action)

    def show_history(self):
        c = self.colors
        win = tk.Toplevel(self.root)
        win.title("Calculation history")
        win.configure(bg=c["panel"])
        win.geometry("350x340")
        tk.Label(win, text="Calculation history", bg=c["panel"], fg=c["text"],
                 font=("Segoe UI", 16, "bold")).pack(pady=12)
        listing = tk.Listbox(win, bg=c["screen"], fg=c["text"], selectbackground=c["accent"],
                             font=("Segoe UI", 11), relief="flat")
        listing.pack(fill="both", expand=True, padx=12)
        entries = list(reversed(self.history))
        for expr, result in entries:
            listing.insert("end", f"{expr} = {result}")

        def restore(event):
            selection = listing.curselection()
            if selection:
                self.expression = entries[selection[0]][1]
                self.finished = self.error = False
                self.refresh()
                win.destroy()
        listing.bind("<Double-Button-1>", restore)
        tk.Label(win, text="Double-click to reuse a result", bg=c["panel"],
                 fg=c["muted"]).pack(pady=10)


if __name__ == "__main__":
    root = tk.Tk()
    Calculator(root)
    root.mainloop()
