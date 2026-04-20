# The Vault is Live! 🔐

We've successfully created **The Vault** — an end-to-end decentralized video archival tool. 

## What We Built

### 1. The Archival Engine (Backend)
We built a robust Python FastAPI backend that handles the complex workflow of grabbing and securing content:
*   **Downloader Mode (`yt-dlp`)**: Detects if a link is from X (Twitter) or Telegram and pulls the highest quality video format directly from the source before it can be taken down.
*   **Metadata Scraper (`Playwright`)**: Deploys a headless browser to snag a full-page screenshot of the original post and scrape the immediate comment responses. This provides critical "social proof" and context.
*   **Tamper-Proof Hashing (`hashlib`)**: Computes a SHA-256 fingerprint for the downloaded video. If even a single pixel is altered later, the hash changes, proving manipulation.
*   **IPFS Upload (`Pinata`)**: Packages the video and the metadata JSON together and pushes them to Pinata, securing them on the InterPlanetary File System so no centralized authority can delete them.

### 2. The Dashboard (Frontend)
We created a sleek, dark-themed, glassmorphism UI from scratch using vanilla HTML, CSS, and JS (no heavy frameworks).
*   **Vault Panel**: A simple interface to paste a URL and watch the real-time background progress (downloading → scraping → hashing → uploading).
*   **Archive View**: A dedicated dashboard to browse everything you've saved, complete with local search and filtering capabilities.
*   **Verification Tool**: A built-in inspector that can take any Vault ID, re-hash the local file, and check it against the original fingerprint to mathematically prove the video's authenticity.

## Visual Tour

Here's how your new tool looks in action:

![The Vault Dashboard showing the successful Pinata connection](file:///C:/Users/omkar/.gemini/antigravity/brain/d77bbae3-4f60-46ee-b3bc-9dfd8de93eab/vault_dashboard_verification_1775558547286.png)

> [!TIP]
> **Try Your First Vault:** Go to `http://localhost:8000`, grab a link to an interesting or controversial clip on X, and hit "Vault It". 

> [!NOTE] 
> Because X is highly protective against scraping, the Playwright screenshot stage might occasionally fail due to login walls or bot protection. However, the video will still be successfully downloaded and uploaded to IPFS.

Your "Anti-Gravity" architecture is fully operational! If you have any questions or want to dive into adding more features down the line, just let me know.
