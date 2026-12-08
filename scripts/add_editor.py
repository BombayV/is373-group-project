"""Run privately in the server checkout to provision another team editor."""
import getpass
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

if not sys.stdin.isatty():
    raise SystemExit('Use your own interactive terminal for editor setup.')
root = Path(__file__).resolve().parents[1]
settings = root / '.env'
lines = settings.read_text().splitlines()
username = input('Editor account name: ').strip()
if not username or len(username) > 100:
    raise SystemExit('A short nonempty account name is required.')
password = getpass.getpass('New editor password (hidden): ')
if len(password) < 16 or password != getpass.getpass('Confirm password (hidden): '):
    raise SystemExit('Use a matching password of at least 16 characters.')
index = next(i for i, line in enumerate(lines) if line.startswith('EDITOR_ACCOUNTS_JSON='))
accounts = json.loads(lines[index].split('=', 1)[1].strip("'"))
if username in accounts:
    raise SystemExit('That account already exists. No change made.')
salt = secrets.token_hex(16)
accounts[username] = salt + '$' + hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 210000).hex()
lines[index] = "EDITOR_ACCOUNTS_JSON='" + json.dumps(accounts, separators=(',', ':')) + "'"
temp = root / '.env.new'
fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as stream:
    stream.write('\n'.join(lines) + '\n')
temp.replace(settings)
print('Editor provisioned. Run docker compose up -d --no-deps web to load the new account.')
