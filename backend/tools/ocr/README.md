# Text recognition for scanned papers

`ocr.swift` reads page images with Apple Vision (on this Mac, offline, free; English and Hindi).
The admin "Extract questions" step uses it for PDF pages that have no text layer.

Build once (needs the Xcode command-line tools), then restart the backend:

    swiftc -O backend/tools/ocr/ocr.swift -o ~/agriengg-server/bin/agri-ocr

The backend looks for `~/agriengg-server/bin/agri-ocr` (or the path in the `OCR_COMMAND` environment variable).
Without it, scanned papers still upload, and extraction says that OCR is not available.
