#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Google Drive Sync for UI/UX Pro Max
Sync design data CSV files with Google Drive or Google Sheets.

Usage:
  python google_drive_sync.py auth               # Set up OAuth2 credentials
  python google_drive_sync.py pull               # Download CSV files from Drive
  python google_drive_sync.py push               # Upload CSV files to Drive
  python google_drive_sync.py list               # List files in connected folder
  python google_drive_sync.py status             # Show connection status

Setup:
  1. Go to https://console.cloud.google.com/
  2. Create a project and enable the Google Drive API
  3. Create OAuth 2.0 credentials (Desktop app)
  4. Download credentials as 'credentials.json' to this directory
  5. Run: python google_drive_sync.py auth

Environment variables (alternative to interactive setup):
  GOOGLE_DRIVE_FOLDER_ID   - Target folder ID in Google Drive
  GOOGLE_CREDENTIALS_FILE  - Path to credentials.json (default: credentials.json)
  GOOGLE_TOKEN_FILE        - Path to token.json (default: token.json)
"""

import argparse
import json
import os
import sys
import io
import shutil
from pathlib import Path

# Force UTF-8 output
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
if sys.stderr.encoding and sys.stderr.encoding.lower() != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Paths
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR.parent / 'data'
CONFIG_FILE = SCRIPT_DIR / '.drive_config.json'
DEFAULT_CREDENTIALS_FILE = SCRIPT_DIR / 'credentials.json'
DEFAULT_TOKEN_FILE = SCRIPT_DIR / 'token.json'

# Google Drive API scopes
SCOPES = [
    'https://www.googleapis.com/auth/drive.file',
    'https://www.googleapis.com/auth/spreadsheets.readonly',
]

# CSV files managed by this tool
MANAGED_CSV_FILES = [
    'products.csv',
    'styles.csv',
    'colors.csv',
    'typography.csv',
    'landing.csv',
    'charts.csv',
    'ux-guidelines.csv',
    'google-fonts.csv',
    'icons.csv',
    'design.csv',
    'ui-reasoning.csv',
]


def load_config() -> dict:
    """Load drive configuration from config file."""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_config(config: dict) -> None:
    """Save drive configuration to config file."""
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)


def get_credentials_path() -> Path:
    env_path = os.environ.get('GOOGLE_CREDENTIALS_FILE')
    return Path(env_path) if env_path else DEFAULT_CREDENTIALS_FILE


def get_token_path() -> Path:
    env_path = os.environ.get('GOOGLE_TOKEN_FILE')
    return Path(env_path) if env_path else DEFAULT_TOKEN_FILE


def check_dependencies() -> bool:
    """Check if required Google API libraries are installed."""
    try:
        import google.auth  # noqa: F401
        import google_auth_oauthlib  # noqa: F401
        import googleapiclient  # noqa: F401
        return True
    except ImportError:
        return False


def install_dependencies() -> bool:
    """Prompt user to install required dependencies."""
    print("Google API libraries are required for Drive sync.")
    print("Install with:")
    print()
    print("  pip install google-auth google-auth-oauthlib google-api-python-client")
    print()
    response = input("Install now? [y/N] ").strip().lower()
    if response == 'y':
        import subprocess
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'install',
             'google-auth', 'google-auth-oauthlib', 'google-api-python-client'],
            check=False
        )
        return result.returncode == 0
    return False


def get_drive_service():
    """Get authenticated Google Drive service."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    token_path = get_token_path()
    credentials_path = get_credentials_path()
    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not credentials_path.exists():
                print(f"Error: credentials.json not found at {credentials_path}")
                print()
                print("To set up Google Drive:")
                print("  1. Visit https://console.cloud.google.com/")
                print("  2. Create a project and enable the Drive API")
                print("  3. Create OAuth 2.0 credentials (Desktop app type)")
                print(f"  4. Download as {credentials_path}")
                print("  5. Run: python google_drive_sync.py auth")
                sys.exit(1)

            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
            creds = flow.run_local_server(port=0)

        with open(str(token_path), 'w') as f:
            f.write(creds.to_json())

    return build('drive', 'v3', credentials=creds)


def cmd_auth(args) -> None:
    """Set up Google OAuth2 authentication."""
    credentials_path = get_credentials_path()

    if not credentials_path.exists():
        print("credentials.json not found.")
        print()
        print("Steps to get credentials:")
        print("  1. Go to https://console.cloud.google.com/")
        print("  2. Select or create a project")
        print("  3. Go to APIs & Services > Enable APIs > enable 'Google Drive API'")
        print("  4. Go to APIs & Services > Credentials")
        print("  5. Click 'Create Credentials' > 'OAuth client ID'")
        print("  6. Select 'Desktop app', click Create")
        print(f"  7. Download the JSON file and save as: {credentials_path}")
        print()
        print("Then run this command again.")
        sys.exit(1)

    print("Authenticating with Google Drive...")
    service = get_drive_service()

    # Test the connection
    result = service.files().list(pageSize=1, fields='files(id, name)').execute()
    print("Authentication successful!")

    # Optionally set a folder ID
    config = load_config()
    folder_id = os.environ.get('GOOGLE_DRIVE_FOLDER_ID') or config.get('folder_id')

    if not folder_id:
        print()
        print("Would you like to link a specific Google Drive folder for syncing?")
        print("(You can find the folder ID in the URL when viewing the folder in Drive)")
        print("Example: https://drive.google.com/drive/folders/<FOLDER_ID>")
        print()
        folder_id = input("Folder ID (leave blank to use root): ").strip()
        if folder_id:
            config['folder_id'] = folder_id
            save_config(config)
            print(f"Folder ID saved: {folder_id}")
        else:
            print("Using Google Drive root folder.")

    print()
    print("Setup complete! Run 'python google_drive_sync.py status' to verify.")


def cmd_status(args) -> None:
    """Show current Google Drive connection status."""
    print("=== Google Drive Sync Status ===")
    print()

    # Check dependencies
    has_deps = check_dependencies()
    print(f"  Dependencies:   {'installed' if has_deps else 'NOT installed'}")

    # Check credentials
    credentials_path = get_credentials_path()
    print(f"  credentials.json: {'found' if credentials_path.exists() else 'NOT found'}")

    # Check token
    token_path = get_token_path()
    print(f"  token.json:     {'found (authenticated)' if token_path.exists() else 'NOT found (run auth)'}")

    # Check config
    config = load_config()
    folder_id = os.environ.get('GOOGLE_DRIVE_FOLDER_ID') or config.get('folder_id', 'root')
    print(f"  Drive folder:   {folder_id}")

    # Count local CSV files
    csv_count = sum(1 for f in MANAGED_CSV_FILES if (DATA_DIR / f).exists())
    print(f"  Local CSV files: {csv_count}/{len(MANAGED_CSV_FILES)} found in {DATA_DIR}")

    print()

    if has_deps and token_path.exists():
        try:
            service = get_drive_service()
            about = service.about().get(fields='user').execute()
            user = about.get('user', {})
            print(f"  Connected as:   {user.get('displayName', 'Unknown')} ({user.get('emailAddress', '')})")
            print()
            print("Status: CONNECTED")
        except Exception as e:
            print(f"  Connection error: {e}")
            print()
            print("Status: ERROR - run 'python google_drive_sync.py auth' to re-authenticate")
    elif not has_deps:
        print("Status: NOT READY - install dependencies first")
        print("  Run: pip install google-auth google-auth-oauthlib google-api-python-client")
    else:
        print("Status: NOT AUTHENTICATED - run 'python google_drive_sync.py auth'")


def cmd_list(args) -> None:
    """List CSV files in the connected Google Drive folder."""
    service = get_drive_service()
    config = load_config()
    folder_id = os.environ.get('GOOGLE_DRIVE_FOLDER_ID') or config.get('folder_id', 'root')

    query = f"'{folder_id}' in parents and mimeType='text/csv' and trashed=false"
    results = service.files().list(
        q=query,
        pageSize=50,
        fields='files(id, name, size, modifiedTime)',
        orderBy='name'
    ).execute()

    files = results.get('files', [])
    if not files:
        print(f"No CSV files found in Drive folder: {folder_id}")
        return

    print(f"CSV files in Google Drive folder ({folder_id}):")
    print()
    for f in files:
        size_kb = int(f.get('size', 0)) // 1024
        modified = f.get('modifiedTime', '')[:10]
        print(f"  {f['name']:<30} {size_kb:>6}KB  {modified}  [{f['id']}]")
    print()
    print(f"Total: {len(files)} files")


def cmd_pull(args) -> None:
    """Download CSV files from Google Drive to local data directory."""
    from googleapiclient.http import MediaIoBaseDownload

    service = get_drive_service()
    config = load_config()
    folder_id = os.environ.get('GOOGLE_DRIVE_FOLDER_ID') or config.get('folder_id', 'root')

    query = f"'{folder_id}' in parents and mimeType='text/csv' and trashed=false"
    results = service.files().list(
        q=query,
        pageSize=50,
        fields='files(id, name)',
        orderBy='name'
    ).execute()

    files = results.get('files', [])
    if not files:
        print(f"No CSV files found in Google Drive folder: {folder_id}")
        return

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    skipped = 0

    for file in files:
        name = file['name']
        dest = DATA_DIR / name

        if not args.force and dest.exists():
            print(f"  skip  {name} (already exists, use --force to overwrite)")
            skipped += 1
            continue

        print(f"  pull  {name}", end=' ', flush=True)
        request = service.files().get_media(fileId=file['id'])

        with io.BytesIO() as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            content = fh.getvalue().decode('utf-8')

        with open(dest, 'w', encoding='utf-8', newline='') as f:
            f.write(content)

        print("done")
        downloaded += 1

    print()
    print(f"Downloaded: {downloaded} files, Skipped: {skipped} files")
    print(f"Data saved to: {DATA_DIR}")


def cmd_push(args) -> None:
    """Upload local CSV files to Google Drive."""
    from googleapiclient.http import MediaFileUpload

    service = get_drive_service()
    config = load_config()
    folder_id = os.environ.get('GOOGLE_DRIVE_FOLDER_ID') or config.get('folder_id', 'root')

    # Get existing files in Drive to check for updates vs uploads
    query = f"'{folder_id}' in parents and mimeType='text/csv' and trashed=false"
    results = service.files().list(
        q=query,
        pageSize=100,
        fields='files(id, name)',
    ).execute()
    existing = {f['name']: f['id'] for f in results.get('files', [])}

    files_to_push = []
    if args.files:
        for fname in args.files:
            p = DATA_DIR / fname if not Path(fname).is_absolute() else Path(fname)
            if p.exists():
                files_to_push.append(p)
            else:
                print(f"  warn  {fname} not found, skipping")
    else:
        files_to_push = [DATA_DIR / f for f in MANAGED_CSV_FILES if (DATA_DIR / f).exists()]

    if not files_to_push:
        print("No CSV files found to push.")
        return

    uploaded = 0
    updated = 0

    for path in files_to_push:
        name = path.name
        media = MediaFileUpload(str(path), mimetype='text/csv', resumable=False)

        if name in existing:
            print(f"  update  {name}", end=' ', flush=True)
            service.files().update(
                fileId=existing[name],
                media_body=media,
            ).execute()
            updated += 1
        else:
            print(f"  upload  {name}", end=' ', flush=True)
            metadata = {'name': name, 'parents': [folder_id]}
            service.files().create(
                body=metadata,
                media_body=media,
                fields='id',
            ).execute()
            uploaded += 1

        print("done")

    print()
    print(f"Uploaded: {uploaded} new, Updated: {updated} existing")
    print(f"Drive folder: {folder_id}")


def main():
    parser = argparse.ArgumentParser(
        description='Google Drive Sync for UI/UX Pro Max design data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  auth    Set up Google OAuth2 authentication
  pull    Download CSV files from Google Drive to local data/
  push    Upload local data/ CSV files to Google Drive
  list    List CSV files in the connected Drive folder
  status  Show connection and sync status

Examples:
  python google_drive_sync.py auth
  python google_drive_sync.py pull --force
  python google_drive_sync.py push
  python google_drive_sync.py push styles.csv colors.csv
  python google_drive_sync.py list
  python google_drive_sync.py status
        """
    )

    subparsers = parser.add_subparsers(dest='command')

    subparsers.add_parser('auth', help='Set up Google OAuth2 authentication')
    subparsers.add_parser('status', help='Show connection status')
    subparsers.add_parser('list', help='List CSV files in Drive folder')

    pull_parser = subparsers.add_parser('pull', help='Download CSV files from Drive')
    pull_parser.add_argument('--force', '-f', action='store_true',
                              help='Overwrite existing local files')

    push_parser = subparsers.add_parser('push', help='Upload CSV files to Drive')
    push_parser.add_argument('files', nargs='*', metavar='FILE',
                              help='Specific CSV files to push (default: all managed files)')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Check dependencies for commands that need the API
    if args.command in ('pull', 'push', 'list', 'status', 'auth'):
        if not check_dependencies():
            if not install_dependencies():
                print("Error: Required dependencies not installed.")
                print("Run: pip install google-auth google-auth-oauthlib google-api-python-client")
                sys.exit(1)

    commands = {
        'auth': cmd_auth,
        'status': cmd_status,
        'list': cmd_list,
        'pull': cmd_pull,
        'push': cmd_push,
    }

    commands[args.command](args)


if __name__ == '__main__':
    main()
