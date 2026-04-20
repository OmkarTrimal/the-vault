# 🔐 Project Walkthrough: The Vault

**The Vault** is a state-of-the-art decentralized archival tool designed to treat digital content (especially from social media platforms like **X** and **Telegram**) as permanent forensic evidence. 

By combining automated video downloading, browser-based metadata scraping, cryptographic hashing, and decentralized storage (IPFS), it ensures that even if a post is deleted by the original author or censored by a platform, a verifiable "carbon copy" lives on.

---

## 🌟 Key Features

### 1. Robust Video Archival
Powered by `yt-dlp`, the Vault can pull high-definition video from thousands of sources. It doesn't just "link" to a video; it physically preserves the file so it survives even if the original URL goes dark.

### 2. Proof-of-Origin Scraping
Using **Playwright** (an automated headless browser), the Vault "witnesses" the content in its original context.
- **Contextual Screenshots**: Captures the entire webpage exactly as it appeared at the moment of archival.
- **Metadata Extraction**: Scrapes the post text, uploader details, and top comments (on supported platforms like X and Telegram).

### 3. Cryptographic Integrity (SHA-256)
Every archived file is passed through a SHA-256 hashing algorithm. This creates a "digital fingerprint." Even changing a single pixel in an archived video will result in a completely different hash, making it impossible to tamper with the evidence without being detected.

### 4. Decentralized Preservation (IPFS)
Integrating with **Pinata**, the Vault uploads the video and metadata to the InterPlanetary File System (IPFS). 
- Files are identified by their **CID** (Content Identifier).
- They are censorship-resistant and accessible via any public IPFS gateway worldwide.

---

## 🏗️ Technical Architecture

```mermaid
graph TD
    User((User)) -->|Pasts URL| WebApp[Frontend Dashboard]
    WebApp -->|API Request| FastAPI[Backend Server]
    
    subgraph "Processing Logic"
        FastAPI -->|Download| ytdlp[yt-dlp Engine]
        FastAPI -->|Scrape| Playwright[Playwright Browser]
        ytdlp -->|Video File| Hasher[SHA-256 Hasher]
    end
    
    subgraph "Storage Layer"
        Hasher -->|Video + Hash| Pinata[Pinata IPFS]
        Playwright -->|Screenshot + Metadata| Pinata
        FastAPI -->|Index| SQLite[(Local Database)]
    end
    
    Pinata -->|Return CID| User
    SQLite -->|List Records| WebApp
```

---

## 🎯 Use Cases

| Use Case | Description |
| :--- | :--- |
| **Investigative Journalism** | Archiving source material (X posts, Telegram videos) from conflict zones before they are taken down. |
| **Legal Documentation** | Preserving evidence of online harassment or public statements for legal proceedings with a clear timestamp and hash. |
| **Digital Archaeology** | Saving ephemeral social media culture and creator content that would otherwise be lost to "link rot." |
| **Verification & Fact Checking** | Providing a permanent link (IPFS CID) that anyone can use to verify that a specific video existed in a specific context at a specific time. |

---

## 🚀 How to Use It

1.  **Paste your Link**: Copy the URL of any X/Twitter or Telegram post with a video.
2.  **Archive**: Click "Archive." You'll see the system work in real-time (Downloading -> Scraping -> Hashing -> Uploading).
3.  **Explore the Archive**: See your saved videos on the dashboard. You can watch them locally or view the **Public IPFS Link** which works anywhere in the world.
4.  **Verify**: Use the SHA-256 hash provided to prove the file you have is the original one archived by the tool.

---

## 🗺️ Roadmap: What's Next?

- **Cloud Deployment**: Moving to a 24/7 cloud server (Railway) so you don't need your laptop open.
- **Enhanced Verification**: A dedicated "Verify" tool where you can drag-and-drop any video to see if it matches an archival record.
- **More Platforms**: Adding deep scraping support for **YouTube**, **Instagram**, and **TikTok**.
- **Collaborative Vaults**: Allowing shared access to archived evidence for investigative teams.
