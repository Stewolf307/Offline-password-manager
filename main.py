import argparse
import getpass
import sys
from pathlib import Path

from generator import generate_password
from vault import (
    DEFAULT_VAULT_PATH,
    create_vault,
    load_vault,
    rewrite_vault_with_new_password,
    save_vault,
)


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    vault_path = Path(args.vault)

    try:
        if args.command == "init":
            return command_init(vault_path)
        if args.command == "add":
            return command_add(vault_path, args)
        if args.command == "get":
            return command_get(vault_path, args)
        if args.command == "list":
            return command_list(vault_path)
        if args.command == "delete":
            return command_delete(vault_path, args)
        if args.command == "generate":
            print(generate_password(args.length))
            return 0
        if args.command == "change-master":
            return command_change_master(vault_path)
        if args.command == "ui":
            from ui import run

            run()
            return 0
    except (FileExistsError, FileNotFoundError, ValueError, KeyboardInterrupt) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline encrypted password manager")
    parser.add_argument(
        "--vault",
        default=str(DEFAULT_VAULT_PATH),
        help="Path to the encrypted vault file",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="Create a new vault")

    add_parser = subparsers.add_parser("add", help="Add or update a password entry")
    add_parser.add_argument("service", help="Service name, for example github.com")
    add_parser.add_argument("--username", default="", help="Username or email")
    add_parser.add_argument("--password", help="Password. If omitted, you will be prompted")
    add_parser.add_argument("--notes", default="", help="Optional notes")
    add_parser.add_argument(
        "--generate",
        action="store_true",
        help="Generate a password instead of entering one",
    )
    add_parser.add_argument("--length", type=int, default=24, help="Generated password length")

    get_parser = subparsers.add_parser("get", help="Show a password entry")
    get_parser.add_argument("service", help="Service name")
    get_parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy the password to clipboard instead of printing it",
    )

    subparsers.add_parser("list", help="List saved services")

    delete_parser = subparsers.add_parser("delete", help="Delete a password entry")
    delete_parser.add_argument("service", help="Service name")

    generate_parser = subparsers.add_parser("generate", help="Generate a strong password")
    generate_parser.add_argument("--length", type=int, default=24)

    subparsers.add_parser("change-master", help="Change the master password")
    subparsers.add_parser("ui", help="Open the desktop user interface")
    return parser


def command_init(vault_path: Path) -> int:
    password = prompt_new_master_password()
    create_vault(vault_path, password)
    print(f"Created vault: {vault_path}")
    return 0


def command_add(vault_path: Path, args: argparse.Namespace) -> int:
    master_password = getpass.getpass("Master password: ")
    data = load_vault(vault_path, master_password)

    password = args.password
    if args.generate:
        password = generate_password(args.length)
        print(f"Generated password: {password}")
    elif password is None:
        password = getpass.getpass("Entry password: ")

    data["entries"][args.service] = {
        "username": args.username,
        "password": password,
        "notes": args.notes,
    }
    save_vault(vault_path, master_password, data)
    print(f"Saved entry: {args.service}")
    return 0


def command_get(vault_path: Path, args: argparse.Namespace) -> int:
    master_password = getpass.getpass("Master password: ")
    data = load_vault(vault_path, master_password)
    entry = data["entries"].get(args.service)
    if entry is None:
        raise ValueError(f"No entry found for: {args.service}")

    print(f"Service:  {args.service}")
    print(f"Username: {entry.get('username', '')}")
    if args.copy:
        copy_to_clipboard(entry.get("password", ""))
        print("Password copied to clipboard.")
    else:
        print(f"Password: {entry.get('password', '')}")
    if entry.get("notes"):
        print(f"Notes:    {entry['notes']}")
    return 0


def command_list(vault_path: Path) -> int:
    master_password = getpass.getpass("Master password: ")
    data = load_vault(vault_path, master_password)
    services = sorted(data["entries"])
    if not services:
        print("No entries saved.")
        return 0
    for service in services:
        username = data["entries"][service].get("username", "")
        suffix = f" ({username})" if username else ""
        print(f"{service}{suffix}")
    return 0


def command_delete(vault_path: Path, args: argparse.Namespace) -> int:
    master_password = getpass.getpass("Master password: ")
    data = load_vault(vault_path, master_password)
    if args.service not in data["entries"]:
        raise ValueError(f"No entry found for: {args.service}")

    confirmation = input(f"Delete {args.service}? Type yes to confirm: ")
    if confirmation != "yes":
        print("Delete cancelled.")
        return 0

    del data["entries"][args.service]
    save_vault(vault_path, master_password, data)
    print(f"Deleted entry: {args.service}")
    return 0


def command_change_master(vault_path: Path) -> int:
    old_password = getpass.getpass("Current master password: ")
    new_password = prompt_new_master_password()
    rewrite_vault_with_new_password(vault_path, old_password, new_password)
    print("Master password changed.")
    return 0


def prompt_new_master_password() -> str:
    password = getpass.getpass("New master password: ")
    confirmation = getpass.getpass("Confirm master password: ")
    if password != confirmation:
        raise ValueError("Master passwords do not match.")
    if len(password) < 15:
        raise ValueError("Use a master password of at least 15 characters.")
    return password


def copy_to_clipboard(value: str) -> None:
    try:
        import tkinter

        root = tkinter.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(value)
        root.update()
        root.destroy()
    except Exception as exc:
        raise ValueError("Could not copy to clipboard on this system.") from exc


if __name__ == "__main__":
    raise SystemExit(main())
