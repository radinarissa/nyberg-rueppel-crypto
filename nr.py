import secrets
import sys


p = 4919
q = 2459
g = 4


def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


assert is_prime(p) and is_prime(q) and (p - 1) % q == 0 and pow(g, q, p) == 1


LETTERS = "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЬЮЯ "
CODES = [30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 16,
         15, 14, 13, 12, 33, 34, 35, 11, 36, 37, 38, 1, 47, 39, 40, 2]
CODE = dict(zip(LETTERS, CODES))
LETTER = dict(zip(CODES, LETTERS))


def redundancy(m):
    return m * 100 + m


def check_redundancy(M):
    m = M % 100
    if M == m * 100 + m and m in LETTER:
        return LETTER[m]
    return None


def random_exponent():
    return secrets.randbelow(q - 1) + 1


def generate_keys():
    x = random_exponent()
    y = pow(g, x, p)
    return x, y


def encrypt(M, xA, yB, k=None):
    if k is None:
        k = random_exponent()
    yBk = pow(yB, k, p)
    r = M * pow(yBk, -1, p) % p
    s = (xA * r + k) % q
    return r, s, k, yBk


def decrypt(r, s, xB, yA):
    if not (0 < r < p and 0 <= s < q):
        return None, None
    v = pow(g, s, p) * pow(pow(yA, r, p), -1, p) % p
    M = r * pow(v, xB, p) % p
    return M, v


def sign(M, x):
    k = random_exponent()
    r = M * pow(pow(g, k, p), -1, p) % p
    s = (x * r + k) % q
    return r, s


def recover(r, s, y):
    return pow(g, s, p) * pow(pow(y, r, p), -1, p) * r % p


def line(title):
    print("\n" + "=" * 70 + "\n" + title + "\n" + "=" * 70)


def main():
    text = " ".join(sys.argv[1:]).upper() if len(sys.argv) > 1 else "ДА СЕ ИЗПРАТИ ПИСМОТО"
    for ch in text:
        if ch not in CODE:
            sys.exit(f"Символът '{ch}' не е в таблицата (позволени: А-Я и интервал)")

    line("1. Общи параметри")
    print(f"p = {p},  q = {q},  g = {g}")

    line("2. Ключове")
    xA, yA = generate_keys()
    xB, yB = generate_keys()
    print(f"Потребител А: частен x_A = {xA},  публичен y_A = {g}^{xA} mod {p} = {yA}")
    print(f"Потребител В: частен x_B = {xB},  публичен y_B = {g}^{xB} mod {p} = {yB}")

    line(f'3. А криптира "{text}" за В')
    cipher = []
    for ch in text:
        M = redundancy(CODE[ch])
        r, s, k, yBk = encrypt(M, xA, yB)
        cipher.append((r, s))
        print(f"'{ch}': M = {M}, k = {k} | y_B^k = {yBk} | "
              f"r = {M}·{yBk}^-1 mod {p} = {r} | s = ({xA}·{r} + {k}) mod {q} = {s}")
    print("\nКриптограма:", cipher)

    line("4. В декриптира и проверява подписа")
    result = ""
    for r, s in cipher:
        M, v = decrypt(r, s, xB, yA)
        ch = check_redundancy(M)
        result += ch if ch else "?"
        print(f"(r={r}, s={s}): v = {v} | M = {r}·{v}^{xB} mod {p} = {M} -> {ch!r}")
    print(f'\nВъзстановен текст: "{result}"', "- всички подписи са ВАЛИДНИ" if result == text else "")

    line("5. Атака: подправяме s на първата буква")
    r, s = cipher[0]
    fake_s = (s + 1) % q
    M, v = decrypt(r, fake_s, xB, yA)
    print(f"(r={r}, s={fake_s}): M = {M} -> {'ВАЛИДЕН (рядко случайно съвпадение при малките учебни числа - пуснете отново)' if check_redundancy(M) else 'НЕВАЛИДЕН - подмяната е открита'}")

    line("6. Атака: трети потребител (Е) се опитва да декриптира")
    xE, _ = generate_keys()
    M, _ = decrypt(r, s, xE, yA)
    print(f"Е получава M = {M} -> {'случайно съвпадение (рядко при малките учебни числа)' if check_redundancy(M) else 'безсмислено число, Е не може да декриптира'}")

    line("7. Класически подпис на Nyberg-Rueppel (без криптиране)")
    M = redundancy(CODE[text[0]])
    r, s = sign(M, xA)
    M2 = recover(r, s, yA)
    print(f"А подписва '{text[0]}' (M = {M}): r = {r}, s = {s}")
    print(f"Всеки с y_A възстановява: M = {g}^{s}·{yA}^-{r}·{r} mod {p} = {M2} -> {check_redundancy(M2)!r}")
    print("Подписът доказва автора, но НЕ пази тайна - затова за криптиране ползваме т. 4-5.")

    line("8. Ръчният пример от документа (x_A = 7, x_B = 11, k = 5, буква Д)")
    yA7, yB11 = pow(g, 7, p), pow(g, 11, p)
    r, s, _, yBk = encrypt(2626, 7, yB11, k=5)
    M, v = decrypt(r, s, 11, yA7)
    print(f"y_A = {yA7}, y_B = {yB11}, y_B^k = {yBk}, r = {r}, s = {s}, v = {v}, M = {M} -> {check_redundancy(M)!r}")
    assert (yA7, yB11, r, s, v, M) == (1627, 3316, 3246, 596, 1024, 2626)


if __name__ == "__main__":
    main()
