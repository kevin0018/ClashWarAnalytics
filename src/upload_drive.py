import io
import os
import sys
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

# Ensure project root is in python path to import src.config correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import Config

# CONSTANTS
SCOPES = ['https://www.googleapis.com/auth/drive']
SERVICE_ACCOUNT_FILE = Config.SERVICE_ACCOUNT_FILE
LOCAL_FILE = Config.EXCEL_FILENAME
FILE_ID = Config.GOOGLE_DRIVE_FILE_ID
XLSX_MIME_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
GOOGLE_SHEETS_MIME_TYPE = 'application/vnd.google-apps.spreadsheet'


def authenticate():
    """Authenticates with Google using the service account JSON file."""
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        raise FileNotFoundError(
            f"'{SERVICE_ACCOUNT_FILE}' no encontrado en la raiz del proyecto. "
            "No se puede usar Google Drive."
        )

    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return creds


def build_drive_service():
    """Builds an authenticated Google Drive API service."""
    creds = authenticate()
    return build('drive', 'v3', credentials=creds)


def ensure_file_id():
    if not FILE_ID:
        raise ValueError("GOOGLE_DRIVE_FILE_ID no esta configurado en .env")


def download_file(local_path: str = LOCAL_FILE):
    """Downloads the current Drive file before editing it locally."""
    print("[DRIVE] Downloading current file from Google Drive...")
    ensure_file_id()

    service = build_drive_service()
    metadata = service.files().get(fileId=FILE_ID, fields='id,name,mimeType').execute()
    mime_type = metadata.get('mimeType')

    if mime_type == GOOGLE_SHEETS_MIME_TYPE:
        request = service.files().export_media(fileId=FILE_ID, mimeType=XLSX_MIME_TYPE)
    else:
        request = service.files().get_media(fileId=FILE_ID)

    tmp_path = f"{local_path}.download"
    with io.FileIO(tmp_path, 'wb') as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            status, done = downloader.next_chunk()
            if status:
                print(f"[DRIVE] Download progress: {int(status.progress() * 100)}%")

    os.replace(tmp_path, local_path)
    print(f"[DRIVE] Downloaded latest Drive file to: {local_path}")


def update_file(local_path: str = LOCAL_FILE):
    """Uploads the local Excel file to Google Drive, updating the existing file."""
    print("[DRIVE] Starting upload process...")

    # Verify local file exists
    if not os.path.exists(local_path):
        raise FileNotFoundError(
            f"Archivo local '{local_path}' no encontrado. "
            "Se genero el reporte correctamente?"
        )

    ensure_file_id()
    service = build_drive_service()

    try:
        media = MediaFileUpload(
            local_path,
            mimetype=XLSX_MIME_TYPE,
            resumable=True
        )

        print(f"[DRIVE] Updating file with ID: {FILE_ID}...")

        updated_file = service.files().update(
            fileId=FILE_ID,
            media_body=media
        ).execute()

        print(f"[SUCCESS] File updated successfully. ID: {updated_file.get('id')}")

    except Exception as e:
        print(f"[ERROR] Failed to upload to Drive: {e}")
        print("Hint: Ensure the Service Account email has 'Editor' access to the file.")
        raise


if __name__ == '__main__':
    update_file()

