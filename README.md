# <img src="frontend/assets/logo.png" width="40" height="40" align="center"> The Vault

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-05998b.svg)](https://fastapi.tiangolo.com/)
[![IPFS](https://img.shields.io/badge/IPFS-Pinata-62ccf9.svg)](https://www.pinata.cloud/)

**The Vault** is a decentralized video archival and verification engine. It allows users to preserve content from **X (Twitter)** and **Telegram** by creating a permanent, tamper-proof record on the InterPlanetary File System (IPFS). 

In an era of fleeting digital content, The Vault ensures that "deleted" doesn't mean "gone," providing proof-of-origin through automated metadata scraping and cryptographic hashing.

---

## 🌟 Key Features

- **📥 Multi-Platform Support**: Seamlessly download high-quality video content from X and Telegram using `yt-dlp`.
- **📸 Automated Context Preservation**: Uses a headless Chromium instance (`Playwright`) to capture screenshots and scrape comments, preserving the social context of the original post.
- **🔏 Cryptographic Integrity**: Generates a SHA-256 fingerprint for every archived file to ensure and verify data integrity.
- **🌐 Decentralized Storage**: Integrates with [Pinata](https://www.pinata.cloud/) to pin content on **IPFS**, making it censorship-resistant and permanently accessible.
- **🔍 Verification Engine**: Built-in tool to re-verify files against their original hashes to detect any form of tampering.

---

## 🏗️ Architecture

```mermaid
graph TD
    A[User Inputs URL] --> B{Platform Handler}
    B -->|X / Telegram| C[yt-dlp: Download Video]
    B -->|X / Telegram| D[Playwright: Scrape & Screenshot]
    C --> E[SHA-256 Hashing]
    D --> F[Metadata Assembly]
    E --> G[Upload to Pinata/IPFS]
    F --> G
    G --> H[CID & Local SQLite Index]
    H --> I[Dashboard Visibility]
```

---

## 🛠️ Technical Stack

- **Backend**: Python 3.10+ | FastAPI | SQLite (aiosqlite)
- **Scraping**: Playwright (Headless Chromium) | yt-dlp
- **Cryptography**: SHA-256 (hashlib)
- **Storage**: IPFS via Pinata API
- **Frontend**: Vanilla JavaScript (ES6+) | CSS3 (Modern Glassmorphism) | HTML5

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.10 or higher
- Node.js (for Playwright installation)

### 2. Installation
```bash
# Clone the repository
git clone https://github.com/your-username/the-vault.git
cd the-vault

# Install Python dependencies
cd backend
pip install -r requirements.txt

# Install Playwright browser
playwright install chromium
```

### 3. Configuration
Create a `.env` file in the `backend/` directory:
```env
PINATA_JWT=your_pinata_jwt_here
PINATA_GATEWAY=your-gateway.mypinata.cloud
DOWNLOAD_DIR=../downloads
```

### 4. Running the Application
```bash
# Start the FastAPI server
python -m uvicorn main:app --reload
```
Open [http://localhost:8000](http://localhost:8000) to access the dashboard.

---

## 🛡️ Verification Workflow
To ensure a file hasn't been modified:
1. Navigate to the **Verify** tab.
2. Enter the **Vault ID**.
3. The system will re-download the file (if missing) and compare its current SHA-256 hash with the one stored at the time of archiving.

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🤝 Contributing
Contributions are welcome! Please feel free to submit a Pull Request.

---
*Developed with ❤️ for Decentralized Preservation.*
