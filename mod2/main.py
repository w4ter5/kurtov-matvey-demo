import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox
from pathlib import Path
import psycopg2

DB = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "123",
    "port": "5432",
    "connect_timeout": 5
}

DISCOUNT = 25
LOW_STOCK = 3


def get_conn():
    return psycopg2.connect(**DB)


def load_catalog_data():
    today = date.today()
    month_start = today.replace(day=1)

    prev_start = (
        month_start.replace(year=month_start.year - 1, month=12)
        if month_start.month == 1
        else month_start.replace(month=month_start.month - 1)
    )

    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT oi.product_id
                    FROM order_items oi
                    JOIN orders o ON oi.order_id = o.order_id
                    WHERE o.order_date >= %s
                    AND o.order_date < %s
                """, (prev_start, month_start))

                ordered = {row[0] for row in cur.fetchall()}

                cur.execute("""
                    SELECT p.product_id,
                           p.manufacturer,
                           p.product_name,
                           p.category,
                           p.composition,
                           p.price,
                           COALESCE(SUM(si.quantity_available), 0)
                    FROM products p
                    LEFT JOIN stock_items si
                        ON p.product_id = si.product_id
                    GROUP BY p.product_id, p.manufacturer,
                             p.product_name, p.category,
                             p.composition, p.price
                    ORDER BY p.product_id
                """)

                products = cur.fetchall()

    except Exception as e:
        messagebox.showerror(
            "Ошибка БД",
            f"Не удалось загрузить каталог:\n{e}"
        )
        return

    for widget in cards_container.winfo_children():
        widget.destroy()

    for product in products:
        show_card(product, product[0] not in ordered)

    cards_container.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))


def show_card(product, has_discount):
    _, manufacturer, name, category, composition, price, qty = product

    price = float(price)
    bg = "#FF8080" if qty <= LOW_STOCK else "#FFFFFF"

    card = tk.Frame(
        cards_container,
        bd=1,
        relief="solid",
        bg=bg
    )
    card.pack(fill="x", pady=5, padx=5)

    image_frame = tk.Frame(
        card,
        width=120,
        height=120,
        bg=bg
    )
    image_frame.pack(side="left", padx=10, pady=10)
    image_frame.pack_propagate(False)

    if placeholder_image is not None:
        tk.Label(
            image_frame,
            image=placeholder_image,
            bg=bg
        ).pack(expand=True)
    else:
        tk.Label(
            image_frame,
            text="Нет фото",
            bg=bg,
            fg="black",
            font=("Calibri", 11)
        ).pack(expand=True)

    info = tk.Frame(card, bg=bg)
    info.pack(side="left", padx=15, pady=10,
              fill="x", expand=True)

    tk.Label(
        info,
        text=f"{manufacturer} | {name}",
        bg=bg,
        fg="black",
        font=("Calibri", 12, "bold")
    ).pack(anchor="w")

    tk.Label(
        info,
        text=f"Категория: {category}",
        bg=bg,
        fg="black",
        font=("Calibri", 11)
    ).pack(anchor="w")

    tk.Label(
        info,
        text=f"Количество: {qty}",
        bg=bg,
        fg="black",
        font=("Calibri", 11)
    ).pack(anchor="w")

    tk.Label(
        info,
        text=f"Состав: {composition}",
        bg=bg,
        fg="black",
        font=("Calibri", 10),
        wraplength=450,
        justify="left"
    ).pack(anchor="w")

    price_box = tk.Frame(card, bg=bg)
    price_box.pack(side="right", padx=25, pady=10)

    if has_discount:
        tk.Label(
            price_box,
            text=f"{price:.2f} руб.",
            bg=bg,
            fg="#808080",
            font=("Calibri", 11, "overstrike")
        ).pack(anchor="e")

        new_price = price * (100 - DISCOUNT) / 100

        tk.Label(
            price_box,
            text=f"{new_price:.2f} руб.",
            bg=bg,
            fg="black",
            font=("Calibri", 16, "bold")
        ).pack(anchor="e")

        tk.Label(
            price_box,
            text=f"Скидка {DISCOUNT}%",
            bg="#70B2AF",
            fg="black",
            font=("Calibri", 11, "bold"),
            padx=8,
            pady=3
        ).pack(anchor="e", pady=4)

    else:
        tk.Label(
            price_box,
            text=f"{price:.2f} руб.",
            bg=bg,
            fg="black",
            font=("Calibri", 16, "bold")
        ).pack(anchor="e")


window = tk.Tk()
window.title("Чудо Обувь - Каталог")
window.geometry("950x650")
window.configure(bg="#D2F6E7")

try:
    image_path = Path(__file__).parent / "picture.png"
    placeholder_image = tk.PhotoImage(file=str(image_path))

    scale = max(
        1,
        (max(placeholder_image.width(),
             placeholder_image.height()) + 109) // 110
    )

    placeholder_image = placeholder_image.subsample(scale, scale)

except tk.TclError:
    placeholder_image = None

canvas = tk.Canvas(
    window,
    bg="#D2F6E7",
    highlightthickness=0
)

scrollbar = ttk.Scrollbar(
    window,
    orient="vertical",
    command=canvas.yview
)

canvas.configure(yscrollcommand=scrollbar.set)

scrollbar.pack(side="right", fill="y")
canvas.pack(side="left", fill="both", expand=True)

cards_container = tk.Frame(canvas, bg="#D2F6E7")

canvas_window = canvas.create_window(
    (0, 0),
    window=cards_container,
    anchor="nw"
)

canvas.bind(
    "<Configure>",
    lambda e: canvas.itemconfig(canvas_window, width=e.width)
)

cards_container.bind(
    "<Configure>",
    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
)


def on_mousewheel(event):
    if window.tk.call("tk", "windowingsystem") == "aqua":
        canvas.yview_scroll(-int(event.delta), "units")
    else:
        canvas.yview_scroll(int(-event.delta / 120), "units")


canvas.bind_all("<MouseWheel>", on_mousewheel)

load_catalog_data()

window.mainloop()
ы