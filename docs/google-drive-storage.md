# Google Drive as document storage

Private documents (previous-year papers, answer keys, notes) can be kept in a Google Drive
folder instead of `backend/data/documents/`. Only admins can open them through the app; the
files are never served from Drive directly to students.

The folder id and the Google login are kept **only** in `backend/.env` and
`backend/data/gdrive_token.json`, which are never committed (this repository is public).

## 1. Make the folder private

In Google Drive, open the folder → **Share** → *General access* → **Restricted**.
A folder shared with "anyone with the link" would make every uploaded exam paper public.
The connect command below warns if the folder is still link-shared.

## 2. Create a Google OAuth client (once)

1. Go to <https://console.cloud.google.com/>, create a project (e.g. "AgriEngg Mock Tests").
2. **APIs & Services → Library → Google Drive API → Enable.**
3. **APIs & Services → OAuth consent screen**: user type *External*, app name, your email.
   Add your Google account under *Test users*.
   - Apps in *Testing* status get refresh tokens that **expire after 7 days**. Before relying on
     it, click **Publish app** (status *In production*). Google shows an "unverified app" warning
     when you sign in; that is expected for an app only you use.
4. **APIs & Services → Credentials → Create credentials → OAuth client ID → Desktop app.**
   Download the JSON (`client_secret_….json`). Keep it out of the repository.

## 3. Connect (on the machine that runs the API)

```bash
cd backend
# backend/.env must contain GDRIVE_FOLDER_ID=<id after /folders/ in the folder link>
python -m app.gdrive_auth ~/Downloads/client_secret_XXXX.json
```

A browser opens: sign in with the Google account that owns the folder (or has Editor access)
and allow access. The command checks the folder, then saves the login to
`backend/data/gdrive_token.json` (readable only by your user).

Then set `DOCUMENTS_STORAGE=gdrive` in `backend/.env` and restart the API. New uploads go to
the folder, named `kind__exam__year__random.pdf`. Documents uploaded earlier stay where they
are and keep working.

With Docker, run the connect command on your computer and copy `data/gdrive_token.json` into the
backend's data volume.

## How it works

- `backend/app/storage.py`: `GoogleDriveStorage` uses the Drive REST API (resumable upload,
  download, delete) with the saved refresh token; `DocumentStorage` sends new files to the chosen
  backend and reads each file from wherever its key says (`gdrive/<file id>` or a local path).
- Scope: full Drive access (`auth/drive`), needed to add files to a folder the app did not create.
  Use a Google account dedicated to the platform if you prefer to limit what it can reach.
- If the login is revoked or expires, uploads fail with a message saying to run the connect command
  again; nothing is half-saved.
- Later (Week 8) Cloudflare R2/S3 can be added as another backend in the same way.
