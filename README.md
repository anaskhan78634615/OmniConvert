# OmniConvert 2 — website edition
Free, no login. Next.js frontend and optional FastAPI backend. No PWA registration.

## Windows local setup
Install Node.js 22 and Python 3.11. Open this folder in VS Code.
Terminal 1: `cd frontend`, `npm.cmd install`, `npm.cmd run dev`.
Open http://localhost:3000. Browser tools work without backend. AI model downloads on first use.
Terminal 2 (from project root): `cd backend`, `py -3.11 -m venv .venv`, ` .\.venv\Scripts\python.exe -m pip install -r requirements.txt`, ` .\.venv\Scripts\python.exe -m uvicorn main:app --port 8000`.
Install LibreOffice and Tesseract and add executables to PATH for Word-to-PDF and OCR.

## GitHub / Vercel
Push extracted project (not ZIP) to a GitHub repository. Import in Vercel, select frontend as root, Next.js preset, default install/build commands. Browser tools do not need an API URL. For advanced tools set NEXT_PUBLIC_API_URL to HTTPS backend origin (no trailing slash), redeploy. Do not put secrets in NEXT_PUBLIC variables.
## Render backend
Create Web Service from same repository, Docker runtime, root backend, Dockerfile ./Dockerfile. Choose enough RAM for PDF and AI processing; free instances may fail or sleep. Verify /health. Use service URL in Vercel. No paid API required, hosting may cost money.

## Tools and limitations
Browser: resize (physical units converted using DPI; Canvas does not guarantee embedded DPI metadata), crop, rotate/flip, JPEG/PNG/WebP conversion, compression, background removal, PDF merge/split/organize/rotate, PDF-to-JPG, image-to-PDF. Browser image input depends on browser decoding support. AI uses IMG.LY background-removal (review AGPL and model terms before public deployment); first use needs network and sufficient RAM. Backend: BMP/TIFF/ICO output, PDF-to-DOCX, DOCX-to-PDF, PDF compression, OCR. PDF-to-DOCX does not guarantee exact layout or scanned text. Batch results ZIP. Browser PDF organization combines selected pages across inputs. No guaranteed target KB or lossless compression. Public backend requires rate limiting, request-size enforcement at proxy, restricted CORS and resource isolation before unrestricted use. Files sent to backend are processed in memory or temporary directories. No user accounts or database. Review dependency licenses (including PyMuPDF and IMG.LY) before public deployment.

## Verification
Source assembled from prior version; full npm install, build, browser AI and deployment not tested in this environment.

## Theme update
Default midnight navy theme, persistent sun/moon toggle, classic and vibrant background-removal swatches and custom colour picker. Transparent output requires a transparency-capable format such as PNG. Existing hosting settings are unchanged.


## Direct PWA installation
Deploy frontend to Vercel as before. Open the HTTPS site in Chrome or Edge and choose Install app from the address bar or browser menu. Android: Chrome menu > Add to Home screen / Install app. iOS: Safari Share > Add to Home Screen. No APK, PWABuilder or custom install button required. Browser support varies. This version uses a manifest and icons, like GST-Billing, without a service worker. If an earlier OmniConvert service worker was deployed, unregister it in browser developer tools and clear its old caches before testing. Internet required.
