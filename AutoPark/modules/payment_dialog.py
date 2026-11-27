"""Dialogue de confirmation avec choix du moyen de paiement."""

import customtkinter as ctk


def choose_payment_method(parent, methods, title, details):
    """Affiche les détails puis retourne le moyen choisi, ou None."""
    if not methods:
        raise ValueError("Aucun moyen de paiement n'est configuré.")

    dialog = ctk.CTkToplevel(parent)
    dialog.title(title)
    dialog.geometry("440x330")
    dialog.resizable(False, False)
    dialog.transient(parent.winfo_toplevel())
    dialog.grab_set()

    result = {"method": None}
    ctk.CTkLabel(
        dialog,
        text=details,
        justify="left",
        font=("Arial", 14),
        wraplength=390,
    ).pack(fill="x", padx=25, pady=(25, 18))

    ctk.CTkLabel(
        dialog,
        text="Moyen de paiement",
        font=("Arial", 13, "bold"),
    ).pack(anchor="w", padx=25, pady=(0, 7))

    selected_method = ctk.StringVar(master=dialog, value=methods[0])
    ctk.CTkOptionMenu(
        dialog,
        values=methods,
        variable=selected_method,
        height=40,
    ).pack(fill="x", padx=25)

    buttons = ctk.CTkFrame(dialog, fg_color="transparent")
    buttons.pack(fill="x", padx=25, pady=25)

    def confirm():
        result["method"] = selected_method.get()
        dialog.destroy()

    ctk.CTkButton(
        buttons,
        text="Confirmer le paiement",
        command=confirm,
    ).pack(side="left", expand=True, fill="x", padx=(0, 6))
    ctk.CTkButton(
        buttons,
        text="Annuler",
        fg_color="#475569",
        hover_color="#334155",
        command=dialog.destroy,
    ).pack(side="left", expand=True, fill="x", padx=(6, 0))

    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    dialog.wait_window()
    return result["method"]
