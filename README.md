# Offline Password Manager

A local-only Python password manager. It stores your saved passwords in an encrypted vault file and unlocks that vault with one master password.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

Open the desktop interface:

```powershell
python main.py ui
```

Create a new vault:

```powershell
python main.py init
```

Add or update an entry:

```powershell
python main.py add github.com --username myname
```

Show an entry:

```powershell
python main.py get github.com
```

Copy a password to the clipboard:

```powershell
python main.py get github.com --copy
```

List entries:

```powershell
python main.py list
```

Delete an entry:

```powershell
python main.py delete github.com
```

Generate a strong password:

```powershell
python main.py generate --length 24
```

Change the master password:

```powershell
python main.py change-master
```

Use a custom vault path:

```powershell
python main.py --vault C:\Users\you\secrets\personal.vault list
```

## Security Notes

- The vault is encrypted with AES-GCM.
- The encryption key is derived from your master password using Argon2id.
- The master password is never stored.
- The vault file contains the salt, KDF settings, nonce, and encrypted data.
- If you forget the master password, the vault cannot be recovered.
