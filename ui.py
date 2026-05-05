from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from generator import generate_password
from vault import DEFAULT_VAULT_PATH, create_vault, load_vault, save_vault


class PasswordManagerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Offline Password Manager")
        self.geometry("920x560")
        self.minsize(780, 500)

        self.vault_path = DEFAULT_VAULT_PATH
        self.master_password = ""
        self.data = {"entries": {}}
        self.selected_service = ""
        self.password_visible = False

        self.configure_style()
        self.show_lock_screen()

    def configure_style(self) -> None:
        self.configure(bg="#f5f7fb")
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#f5f7fb")
        style.configure("Panel.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f5f7fb", foreground="#1f2937")
        style.configure("Panel.TLabel", background="#ffffff", foreground="#1f2937")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Subtitle.TLabel", foreground="#64748b")
        style.configure("TButton", padding=(12, 7))
        style.configure("Primary.TButton", padding=(14, 8))
        style.configure("Danger.TButton", foreground="#991b1b")
        style.configure("Treeview", rowheight=30, fieldbackground="#ffffff")

    def clear_window(self) -> None:
        for child in self.winfo_children():
            child.destroy()

    def show_lock_screen(self) -> None:
        self.clear_window()

        shell = ttk.Frame(self, padding=28)
        shell.pack(fill=tk.BOTH, expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(0, weight=1)

        panel = ttk.Frame(shell, style="Panel.TFrame", padding=28)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Offline Password Manager", style="Title.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8)
        )
        ttk.Label(
            panel,
            text="Your encrypted vault stays on this computer.",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 24))

        path_var = tk.StringVar(value=str(self.vault_path))
        password_var = tk.StringVar()

        ttk.Label(panel, text="Vault file", style="Panel.TLabel").grid(
            row=2, column=0, sticky="w", pady=8
        )
        ttk.Entry(panel, textvariable=path_var).grid(row=2, column=1, sticky="ew", pady=8)
        ttk.Button(
            panel,
            text="Browse",
            command=lambda: self.choose_vault_file(path_var),
        ).grid(row=2, column=2, sticky="e", padx=(10, 0), pady=8)

        ttk.Label(panel, text="Master password", style="Panel.TLabel").grid(
            row=3, column=0, sticky="w", pady=8
        )
        password_entry = ttk.Entry(panel, textvariable=password_var, show="*")
        password_entry.grid(row=3, column=1, columnspan=2, sticky="ew", pady=8)
        password_entry.focus_set()

        button_row = ttk.Frame(panel, style="Panel.TFrame")
        button_row.grid(row=4, column=0, columnspan=3, sticky="e", pady=(18, 0))
        ttk.Button(
            button_row,
            text="Create Vault",
            command=lambda: self.create_new_vault(path_var.get(), password_var.get()),
        ).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(
            button_row,
            text="Unlock",
            style="Primary.TButton",
            command=lambda: self.unlock_vault(path_var.get(), password_var.get()),
        ).pack(side=tk.LEFT)

        self.bind("<Return>", lambda _event: self.unlock_vault(path_var.get(), password_var.get()))

    def choose_vault_file(self, path_var: tk.StringVar) -> None:
        filename = filedialog.asksaveasfilename(
            title="Choose vault file",
            defaultextension=".vault",
            filetypes=[("Vault files", "*.vault"), ("All files", "*.*")],
        )
        if filename:
            path_var.set(filename)

    def create_new_vault(self, path_text: str, password: str) -> None:
        if not self.validate_master_password(password):
            return
        confirmation = simpledialog.askstring(
            "Confirm Master Password",
            "Confirm master password:",
            show="*",
            parent=self,
        )
        if confirmation is None:
            return
        if confirmation != password:
            messagebox.showerror("Create Vault", "Master passwords do not match.")
            return

        try:
            path = Path(path_text)
            create_vault(path, password)
            self.vault_path = path
            self.master_password = password
            self.data = load_vault(path, password)
            self.show_manager()
        except Exception as exc:
            messagebox.showerror("Create Vault", str(exc))

    def unlock_vault(self, path_text: str, password: str) -> None:
        if not password:
            messagebox.showerror("Unlock Vault", "Enter your master password.")
            return
        try:
            path = Path(path_text)
            self.data = load_vault(path, password)
            self.vault_path = path
            self.master_password = password
            self.show_manager()
        except Exception as exc:
            messagebox.showerror("Unlock Vault", str(exc))

    def validate_master_password(self, password: str) -> bool:
        if len(password) < 15:
            messagebox.showerror(
                "Master Password",
                "Use a master password of at least 15 characters.",
            )
            return False
        return True

    def show_manager(self) -> None:
        self.clear_window()
        self.unbind("<Return>")

        root = ttk.Frame(self, padding=18)
        root.pack(fill=tk.BOTH, expand=True)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(root, style="Panel.TFrame", padding=14)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        sidebar.rowconfigure(2, weight=1)

        ttk.Label(sidebar, text="Vault", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_args: self.refresh_entries())
        ttk.Entry(sidebar, textvariable=self.search_var).grid(
            row=1, column=0, sticky="ew", pady=(12, 10)
        )

        self.entry_list = tk.Listbox(
            sidebar,
            width=28,
            activestyle="none",
            borderwidth=0,
            highlightthickness=1,
            highlightcolor="#cbd5e1",
            selectbackground="#2563eb",
            selectforeground="#ffffff",
        )
        self.entry_list.grid(row=2, column=0, sticky="nsew")
        self.entry_list.bind("<<ListboxSelect>>", self.load_selected_entry)

        ttk.Button(sidebar, text="New Entry", command=self.new_entry).grid(
            row=3, column=0, sticky="ew", pady=(12, 0)
        )
        ttk.Button(sidebar, text="Lock", command=self.lock_vault).grid(
            row=4, column=0, sticky="ew", pady=(8, 0)
        )

        form = ttk.Frame(root, style="Panel.TFrame", padding=18)
        form.grid(row=0, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)
        form.rowconfigure(4, weight=1)

        ttk.Label(form, text="Entry Details", style="Title.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 14)
        )

        self.service_var = tk.StringVar()
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.add_labeled_entry(form, "Service", self.service_var, 1)
        self.add_labeled_entry(form, "Username", self.username_var, 2)

        ttk.Label(form, text="Password", style="Panel.TLabel").grid(row=3, column=0, sticky="w")
        self.password_entry = ttk.Entry(form, textvariable=self.password_var, show="*")
        self.password_entry.grid(row=3, column=1, sticky="ew", pady=8)
        ttk.Button(form, text="Show", command=self.toggle_password).grid(
            row=3, column=2, sticky="ew", padx=(10, 0), pady=8
        )

        ttk.Label(form, text="Notes", style="Panel.TLabel").grid(
            row=4, column=0, sticky="nw", pady=(8, 0)
        )
        self.notes_text = tk.Text(form, height=8, wrap="word", borderwidth=1, relief="solid")
        self.notes_text.grid(row=4, column=1, columnspan=2, sticky="nsew", pady=8)

        actions = ttk.Frame(form, style="Panel.TFrame")
        actions.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(14, 0))
        actions.columnconfigure(0, weight=1)

        left_actions = ttk.Frame(actions, style="Panel.TFrame")
        left_actions.grid(row=0, column=0, sticky="w")
        ttk.Button(left_actions, text="Generate", command=self.generate_into_password).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        ttk.Button(left_actions, text="Copy Password", command=self.copy_password).pack(
            side=tk.LEFT
        )

        right_actions = ttk.Frame(actions, style="Panel.TFrame")
        right_actions.grid(row=0, column=1, sticky="e")
        ttk.Button(right_actions, text="Delete", style="Danger.TButton", command=self.delete_entry).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        ttk.Button(right_actions, text="Save", style="Primary.TButton", command=self.save_entry).pack(
            side=tk.LEFT
        )

        self.status_var = tk.StringVar(value=f"Unlocked: {self.vault_path}")
        ttk.Label(form, textvariable=self.status_var, style="Subtitle.TLabel").grid(
            row=6, column=0, columnspan=3, sticky="w", pady=(14, 0)
        )

        self.refresh_entries()
        self.new_entry()

    def add_labeled_entry(
        self,
        parent: ttk.Frame,
        label: str,
        variable: tk.StringVar,
        row: int,
    ) -> None:
        ttk.Label(parent, text=label, style="Panel.TLabel").grid(row=row, column=0, sticky="w")
        ttk.Entry(parent, textvariable=variable).grid(
            row=row,
            column=1,
            columnspan=2,
            sticky="ew",
            pady=8,
        )

    def refresh_entries(self) -> None:
        query = self.search_var.get().strip().lower()
        services = sorted(self.data["entries"])
        if query:
            services = [service for service in services if query in service.lower()]

        self.entry_list.delete(0, tk.END)
        for service in services:
            username = self.data["entries"][service].get("username", "")
            display = f"{service}  ({username})" if username else service
            self.entry_list.insert(tk.END, display)

    def load_selected_entry(self, _event: tk.Event) -> None:
        selection = self.entry_list.curselection()
        if not selection:
            return
        display = self.entry_list.get(selection[0])
        service = display.split("  (", 1)[0]
        entry = self.data["entries"][service]
        self.selected_service = service
        self.service_var.set(service)
        self.username_var.set(entry.get("username", ""))
        self.password_var.set(entry.get("password", ""))
        self.notes_text.delete("1.0", tk.END)
        self.notes_text.insert("1.0", entry.get("notes", ""))
        self.set_status(f"Loaded {service}")

    def new_entry(self) -> None:
        self.selected_service = ""
        self.service_var.set("")
        self.username_var.set("")
        self.password_var.set("")
        self.notes_text.delete("1.0", tk.END)
        self.set_status("Ready for a new entry.")

    def save_entry(self) -> None:
        service = self.service_var.get().strip()
        if not service:
            messagebox.showerror("Save Entry", "Service is required.")
            return

        old_service = self.selected_service
        if old_service and old_service != service:
            self.data["entries"].pop(old_service, None)

        self.data["entries"][service] = {
            "username": self.username_var.get().strip(),
            "password": self.password_var.get(),
            "notes": self.notes_text.get("1.0", tk.END).strip(),
        }
        try:
            save_vault(self.vault_path, self.master_password, self.data)
            self.selected_service = service
            self.refresh_entries()
            self.select_service(service)
            self.set_status(f"Saved {service}")
        except Exception as exc:
            messagebox.showerror("Save Entry", str(exc))

    def delete_entry(self) -> None:
        service = self.service_var.get().strip()
        if not service or service not in self.data["entries"]:
            messagebox.showerror("Delete Entry", "Choose a saved entry first.")
            return
        if not messagebox.askyesno("Delete Entry", f"Delete {service}?"):
            return

        del self.data["entries"][service]
        try:
            save_vault(self.vault_path, self.master_password, self.data)
            self.refresh_entries()
            self.new_entry()
            self.set_status(f"Deleted {service}")
        except Exception as exc:
            messagebox.showerror("Delete Entry", str(exc))

    def select_service(self, service: str) -> None:
        for index in range(self.entry_list.size()):
            display = self.entry_list.get(index)
            if display == service or display.startswith(f"{service}  ("):
                self.entry_list.selection_clear(0, tk.END)
                self.entry_list.selection_set(index)
                self.entry_list.see(index)
                return

    def generate_into_password(self) -> None:
        self.password_var.set(generate_password(24))
        self.set_status("Generated a new password.")

    def copy_password(self) -> None:
        password = self.password_var.get()
        if not password:
            messagebox.showerror("Copy Password", "No password to copy.")
            return
        self.clipboard_clear()
        self.clipboard_append(password)
        self.after(30000, self.clear_clipboard_if_same, password)
        self.set_status("Password copied. Clipboard clears in 30 seconds.")

    def clear_clipboard_if_same(self, password: str) -> None:
        try:
            if self.clipboard_get() == password:
                self.clipboard_clear()
                self.set_status("Clipboard cleared.")
        except tk.TclError:
            pass

    def toggle_password(self) -> None:
        self.password_visible = not self.password_visible
        self.password_entry.configure(show="" if self.password_visible else "*")

    def lock_vault(self) -> None:
        self.master_password = ""
        self.data = {"entries": {}}
        self.selected_service = ""
        self.show_lock_screen()

    def set_status(self, text: str) -> None:
        self.status_var.set(text)


def run() -> None:
    app = PasswordManagerApp()
    app.mainloop()


if __name__ == "__main__":
    run()
