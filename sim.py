import re
import tkinter as tk
from tkinter import ttk, messagebox

import nr

PRESETS = {
    "Учебни: p=4919, q=2459, g=4": (4919, 2459, 4),
    "Учебни: p=5087, q=2543, g=4": (5087, 2543, 4),
    "Учебни: p=5507, q=2753, g=4": (5507, 2753, 4),
}
MONO = ("Consolas", 11)


class Simulator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Симулатор: алгоритъм на Nyberg-Rueppel")
        self.geometry("1280x800")
        self.minsize(1000, 650)
        self.cipher_letters = []
        self._build()
        self.apply_preset()
        self.set_keys(7, 11)
        self.log_header("Симулаторът е готов")
        self.log("Стъпки: 1) параметри  2) ключове  3) Криптирай  4) Декриптирай.\n"
                 "Атаки: подправяне, чужд получател, повторно k.")


    def _build(self):
        style = ttk.Style(self)
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("Big.TLabel", font=("Segoe UI", 16, "bold"))

        left = ttk.Frame(self, padding=8)
        left.pack(side="left", fill="y")
        right = ttk.Frame(self, padding=(0, 8, 8, 8))
        right.pack(side="left", fill="both", expand=True)


        f1 = ttk.LabelFrame(left, text="1. Общи параметри", padding=6)
        f1.pack(fill="x", pady=3)
        self.preset = ttk.Combobox(f1, values=list(PRESETS), state="readonly", width=34)
        self.preset.current(0)
        self.preset.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 4))
        self.preset.bind("<<ComboboxSelected>>", lambda e: self.apply_preset())
        self.e_p = self._entry(f1, "p", 1, 0, w=8)
        self.e_q = self._entry(f1, "q", 1, 2, w=8)
        self.e_g = self._entry(f1, "g", 2, 0, w=8)
        ttk.Button(f1, text="Провери параметрите", command=self.check_params).grid(row=2, column=2, columnspan=2, sticky="ew")


        f2 = ttk.LabelFrame(left, text="2. Ключове", padding=6)
        f2.pack(fill="x", pady=3)
        self.e_xa = self._entry(f2, "x_A (частен)", 0, 0, w=8)
        self.e_xb = self._entry(f2, "x_B (частен)", 1, 0, w=8)
        self.l_ya = ttk.Label(f2, text="y_A = ?")
        self.l_ya.grid(row=0, column=2, sticky="w", padx=6)
        self.l_yb = ttk.Label(f2, text="y_B = ?")
        self.l_yb.grid(row=1, column=2, sticky="w", padx=6)
        ttk.Button(f2, text="Изчисли публичните", command=self.compute_keys).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        ttk.Button(f2, text="Случайни ключове", command=self.random_keys).grid(row=2, column=2, sticky="ew", pady=(4, 0), padx=6)


        f3 = ttk.LabelFrame(left, text="3. Криптиране (А → В)", padding=6)
        f3.pack(fill="x", pady=3)
        ttk.Label(f3, text="Текст (А-Я и интервал):").grid(row=0, column=0, columnspan=3, sticky="w")
        self.e_text = ttk.Entry(f3, width=36)
        self.e_text.insert(0, "ДА СЕ ИЗПРАТИ ПИСМОТО")
        self.e_text.grid(row=1, column=0, columnspan=3, sticky="ew")
        self.fixed_k = tk.BooleanVar(value=False)
        ttk.Checkbutton(f3, text="Фиксирано k =", variable=self.fixed_k).grid(row=2, column=0, sticky="w", pady=4)
        self.e_k = ttk.Entry(f3, width=8)
        self.e_k.insert(0, "5")
        self.e_k.grid(row=2, column=1, sticky="w")
        ttk.Button(f3, text="Криптирай", command=self.encrypt).grid(row=3, column=0, columnspan=3, sticky="ew")


        f4 = ttk.LabelFrame(left, text="4. Криптограма (r s на ред) и декриптиране", padding=6)
        f4.pack(fill="x", pady=3)
        self.t_cipher = tk.Text(f4, height=6, width=36, font=MONO)
        self.t_cipher.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Button(f4, text="Декриптирай (В)", command=self.decrypt).grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 2))
        ttk.Button(f4, text="Подправи блок 1", command=self.tamper).grid(row=2, column=0, sticky="ew")
        ttk.Button(f4, text="Чужд получател (Е)", command=self.eve).grid(row=2, column=1, sticky="ew", padx=(4, 0))


        f5 = ttk.LabelFrame(left, text="5. Подпис и атака", padding=6)
        f5.pack(fill="x", pady=3)
        ttk.Button(f5, text="Класически подпис (без тайна)", command=self.signature).pack(fill="x")
        ttk.Button(f5, text="Атака: повторно k → частен ключ", command=self.k_reuse).pack(fill="x", pady=(4, 0))


        self.l_result = ttk.Label(right, text="Резултат: —", style="Big.TLabel")
        self.l_result.pack(fill="x", pady=(0, 6))
        bar = ttk.Frame(right)
        bar.pack(fill="x")
        ttk.Label(bar, text="Стъпки на изчислението").pack(side="left")
        ttk.Button(bar, text="Изчисти", command=lambda: self.t_log.delete("1.0", "end")).pack(side="right")
        self.t_log = tk.Text(right, font=MONO, wrap="word", padx=8, pady=6)
        sb = ttk.Scrollbar(right, command=self.t_log.yview)
        self.t_log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.t_log.pack(fill="both", expand=True)
        self.t_log.tag_configure("h", font=("Consolas", 12, "bold"), foreground="#1F3A68", spacing1=8)
        self.t_log.tag_configure("ok", foreground="#1d7a46", font=("Consolas", 11, "bold"))
        self.t_log.tag_configure("bad", foreground="#b3261e", font=("Consolas", 11, "bold"))
        self.t_log.tag_configure("f", foreground="#555555")

    def _entry(self, parent, label, row, col, w=10):
        ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=(0, 4))
        e = ttk.Entry(parent, width=w)
        e.grid(row=row, column=col + 1, sticky="w", pady=1, padx=(0, 8))
        return e


    def log(self, text, tag=None):
        self.t_log.insert("end", text + "\n", tag)
        self.t_log.see("end")

    def log_header(self, text):
        self.log("\n■ " + text, "h")

    def result(self, text, ok=True):
        self.l_result.configure(text=text, foreground="#1d7a46" if ok else "#b3261e")

    def error(self, msg):
        self.log("ГРЕШКА: " + msg, "bad")
        self.result("Грешка", ok=False)
        messagebox.showerror("Грешка", msg)


    @staticmethod
    def _int(entry, name):
        try:
            return int(entry.get().strip())
        except ValueError:
            raise ValueError(f"{name} трябва да е цяло число")

    def _set(self, entry, value):
        entry.delete(0, "end")
        entry.insert(0, str(value))

    def read_params(self):
        p, q, g = self._int(self.e_p, "p"), self._int(self.e_q, "q"), self._int(self.e_g, "g")
        problems = []
        if not nr.is_prime(p):
            problems.append(f"p = {p} не е просто число")
        if not nr.is_prime(q):
            problems.append(f"q = {q} не е просто число")
        if p > 1 and q > 0 and (p - 1) % q != 0:
            problems.append(f"q не дели p-1 ({p - 1} mod {q} = {(p - 1) % q})")
        if not (1 < g < p) or pow(g, q, p) != 1:
            problems.append(f"g = {g} не е от ред q (g^q mod p трябва да е 1)")
        if p <= 4747:
            problems.append("p трябва да е > 4747, за да се побере R(m) = m·100 + m (най-големият код е 47)")
        if problems:
            raise ValueError("\n".join(problems))
        nr.p, nr.q, nr.g = p, q, g
        return p, q, g

    def read_keys(self):
        p, q, g = self.read_params()
        xa, xb = self._int(self.e_xa, "x_A"), self._int(self.e_xb, "x_B")
        for name, x in (("x_A", xa), ("x_B", xb)):
            if not 1 <= x <= q - 1:
                raise ValueError(f"{name} трябва да е между 1 и q-1 = {q - 1}")
        ya, yb = pow(g, xa, p), pow(g, xb, p)
        self.l_ya.configure(text=f"y_A = {ya}")
        self.l_yb.configure(text=f"y_B = {yb}")
        return xa, ya, xb, yb

    def read_cipher(self):
        blocks = []
        for line in self.t_cipher.get("1.0", "end").splitlines():
            nums = re.findall(r"-?\d+", line)
            if len(nums) >= 2:
                blocks.append((int(nums[0]), int(nums[1])))
        if not blocks:
            raise ValueError("Няма криптограма. Първо натиснете „Криптирай“.")
        return blocks

    def write_cipher(self, blocks):
        self.t_cipher.delete("1.0", "end")
        self.t_cipher.insert("1.0", "\n".join(f"{r} {s}" for r, s in blocks))


    def apply_preset(self):
        p, q, g = PRESETS[self.preset.get()]
        for e, v in ((self.e_p, p), (self.e_q, q), (self.e_g, g)):
            self._set(e, v)
        nr.p, nr.q, nr.g = p, q, g

    def check_params(self):
        try:
            p, q, g = self.read_params()
        except ValueError as e:
            return self.error(str(e))
        self.log_header("Проверка на параметрите")
        self.log(f"p = {p} е просто ✓\nq = {q} е просто ✓\n"
                 f"p-1 = {p - 1} = {(p - 1) // q} · {q} ✓\ng^q mod p = {g}^{q} mod {p} = 1 ✓", "ok")
        self.result("Параметрите са коректни")

    def set_keys(self, xa, xb):
        self._set(self.e_xa, xa)
        self._set(self.e_xb, xb)
        self.compute_keys(silent=True)

    def compute_keys(self, silent=False):
        try:
            xa, ya, xb, yb = self.read_keys()
        except ValueError as e:
            return self.error(str(e))
        if not silent:
            self.log_header("Ключове")
            self.log(f"y_A = g^x_A mod p = {nr.g}^{xa} mod {nr.p} = {ya}\n"
                     f"y_B = g^x_B mod p = {nr.g}^{xb} mod {nr.p} = {yb}")

    def random_keys(self):
        try:
            self.read_params()
        except ValueError as e:
            return self.error(str(e))
        self.set_keys(nr.random_exponent(), nr.random_exponent())
        self.compute_keys()

    def encrypt(self):
        try:
            xa, ya, xb, yb = self.read_keys()
            text = self.e_text.get().upper()
            if not text:
                raise ValueError("Въведете текст")
            bad = sorted({c for c in text if c not in nr.CODE})
            if bad:
                raise ValueError("Символите " + ", ".join(repr(c) for c in bad) + " не са в таблицата (позволени: А-Я и интервал)")
            k_fixed = None
            if self.fixed_k.get():
                k_fixed = self._int(self.e_k, "k")
                if not 1 <= k_fixed <= nr.q - 1:
                    raise ValueError(f"k трябва да е между 1 и q-1 = {nr.q - 1}")
        except ValueError as e:
            return self.error(str(e))

        self.log_header(f'Криптиране на "{text}" (А → В)')
        self.log("r = M · (y_B^k)^-1 mod p,   s = (x_A · r + k) mod q", "f")
        if k_fixed:
            self.log(f"ВНИМАНИЕ: всички букви са с едно и също k = {k_fixed} (само за демонстрация!)", "bad")
        blocks = []
        for ch in text:
            M = nr.redundancy(nr.CODE[ch])
            r, s, k, yBk = nr.encrypt(M, xa, yb, k=k_fixed)
            blocks.append((r, s))
            self.log(f"'{ch}' код {nr.CODE[ch]} → M = {M}, k = {k}\n"
                     f"    y_B^k = {yb}^{k} mod {nr.p} = {yBk}\n"
                     f"    r = {M} · {yBk}^-1 mod {nr.p} = {r}\n"
                     f"    s = ({xa} · {r} + {k}) mod {nr.q} = {s}")
        self.cipher_letters = list(text)
        self.write_cipher(blocks)
        self.log("Криптограма: " + "  ".join(f"({r},{s})" for r, s in blocks), "ok")
        self.result(f"Криптирано: {len(blocks)} блока (r, s)")

    def _decrypt_with(self, x_receiver, title, receiver_name):
        try:
            xa, ya, xb, yb = self.read_keys()
            blocks = self.read_cipher()
        except ValueError as e:
            return self.error(str(e))
        self.log_header(title)
        self.log(f"v = g^s · y_A^-r mod p,   M = r · v^x_{receiver_name} mod p", "f")
        out, invalid = "", 0
        for i, (r, s) in enumerate(blocks, 1):
            M, v = nr.decrypt(r, s, x_receiver, ya)
            if M is None:
                ch = None
                self.log(f"Блок {i} ({r}, {s}): извън интервала 0 < r < p, 0 ≤ s < q → НЕВАЛИДЕН", "bad")
            else:
                ch = nr.check_redundancy(M)
                self.log(f"Блок {i} ({r}, {s}):\n"
                         f"    v = {nr.g}^{s} · {ya}^-{r} mod {nr.p} = {v}\n"
                         f"    M = {r} · {v}^{x_receiver} mod {nr.p} = {M}")
                self.log(f"    {M} = {M % 100}·100 + {M % 100} → '{ch}' ✓" if ch
                         else f"    {M} не е от вида m·100 + m → НЕВАЛИДЕН", "ok" if ch else "bad")
            out += ch if ch else "?"
            invalid += ch is None
        return out, invalid

    def decrypt(self):
        res = self._decrypt_with(self._int_safe(self.e_xb), "Декриптиране от В (с x_B и y_A)", "B")
        if not res:
            return
        out, invalid = res
        if invalid == 0:
            self.log(f'Текст: "{out}" – всички подписи са валидни: изпратено е от А и не е променяно.', "ok")
            self.result(f"✓ {out}")
        else:
            self.log(f'Текст: "{out}" – невалидни блокове: {invalid}. Криптограмата е подправена!', "bad")
            self.result(f"✗ {out}  (невалидни: {invalid})", ok=False)

    def _int_safe(self, entry):
        try:
            return int(entry.get())
        except ValueError:
            return 1

    def tamper(self):
        try:
            blocks = self.read_cipher()
        except ValueError as e:
            return self.error(str(e))
        r, s = blocks[0]
        blocks[0] = (r, (s + 1) % nr.q)
        self.write_cipher(blocks)
        self.log_header("Подправяне")
        self.log(f"Блок 1: s = {s} → {blocks[0][1]}. Натиснете „Декриптирай (В)“.", "bad")
        self.result("Блок 1 е подправен", ok=False)

    def eve(self):
        xe = nr.random_exponent()
        res = self._decrypt_with(xe, f"Чужд получател Е опитва с x_E = {xe}", "E")
        if not res:
            return
        out, invalid = res
        self.log(f'Е получава "{out}" – без x_B съобщението не може да се прочете.', "ok" if invalid else "bad")
        self.result(f"Е вижда: {out}", ok=False)

    def signature(self):
        try:
            xa, ya, xb, yb = self.read_keys()
            text = self.e_text.get().upper() or "Д"
            ch = text[0]
            if ch not in nr.CODE:
                raise ValueError(f"Символът '{ch}' не е в таблицата")
        except ValueError as e:
            return self.error(str(e))
        M = nr.redundancy(nr.CODE[ch])
        r, s = nr.sign(M, xa)
        M2 = nr.recover(r, s, ya)
        self.log_header(f"Класически подпис на '{ch}' (оригиналният Nyberg-Rueppel)")
        self.log("r = M · g^-k mod p,  s = (x_A · r + k) mod q;   възстановяване: M = g^s · y_A^-r · r mod p", "f")
        self.log(f"Подпис: r = {r}, s = {s}\n"
                 f"Всеки с публичния y_A: M = {nr.g}^{s} · {ya}^-{r} · {r} mod {nr.p} = {M2} → '{nr.check_redundancy(M2)}'")
        self.log("Подписът доказва автора, но НЕ пази тайна – затова за криптиране използваме y_B^k.", "bad")
        self.result(f"Подпис ({r}, {s}) → всеки вижда '{nr.check_redundancy(M2)}'")

    def k_reuse(self):
        try:
            xa, ya, xb, yb = self.read_keys()
        except ValueError as e:
            return self.error(str(e))
        q, k = nr.q, nr.random_exponent()
        pairs = [("Д", "А"), ("Б", "В"), ("Е", "Ж"), ("И", "К")]
        for c1, c2 in pairs:
            r1, s1, _, _ = nr.encrypt(nr.redundancy(nr.CODE[c1]), xa, yb, k=k)
            r2, s2, _, _ = nr.encrypt(nr.redundancy(nr.CODE[c2]), xa, yb, k=k)
            if (r1 - r2) % q:
                break
        found = (s1 - s2) * pow((r1 - r2) % q, -1, q) % q
        self.log_header("Атака: две букви криптирани с едно и също k")
        self.log(f"А криптира '{c1}' → (r1={r1}, s1={s1}) и '{c2}' → (r2={r2}, s2={s2}) с k = {k}")
        self.log("s1 - s2 = x_A · (r1 - r2) mod q   ⇒   x_A = (s1 - s2) · (r1 - r2)^-1 mod q", "f")
        self.log(f"x_A = ({s1} - {s2}) · ({r1} - {r2})^-1 mod {q} = {found}")
        self.log(f"Истинският x_A = {xa} → {'СЪВПАДА: частният ключ е разкрит!' if found == xa else 'не съвпада'}", "bad")
        self.log("Извод: k трябва да е ново и случайно при всяко криптиране.", "f")
        self.result(f"Разкрит частен ключ x_A = {found}", ok=False)


if __name__ == "__main__":
    Simulator().mainloop()
