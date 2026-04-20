import json
import logging
from pathlib import Path
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class MetadataScraper:
    """
    Scrapes social media post metadata using Playwright.
    Takes screenshots and captures comments for proof-of-origin.
    
    NOTE: This is best-effort and fragile — social media sites
    frequently change their frontend. The vault will still work
    even if scraping fails.
    """

    def __init__(self):
        self._browser = None
        self._playwright = None

    async def _ensure_browser(self):
        """Initialize Playwright browser if not already running."""
        if self._browser is None:
            try:
                from playwright.async_api import async_playwright
                self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(
                    headless=True,
                    args=['--no-sandbox', '--disable-setuid-sandbox']
                )
                logger.info("Playwright browser launched")
            except Exception as e:
                logger.error(f"Failed to launch Playwright browser: {e}")
                raise Exception(
                    "Playwright browser not available. "
                    "Run 'playwright install chromium' to set up. "
                    f"Error: {str(e)}"
                )

    async def scrape_post(self, url: str, output_dir: str) -> dict:
        """
        Scrape a social media post for metadata.
        
        Args:
            url: URL of the post
            output_dir: Directory to save screenshots and metadata
            
        Returns:
            dict with screenshot_path, comments, and metadata
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        metadata = {
            "original_url": url,
            "scrape_timestamp": datetime.now(timezone.utc).isoformat(),
            "screenshot": None,
            "comments": [],
            "post_text": None,
            "post_author": None,
            "scrape_success": False,
        }

        try:
            await self._ensure_browser()
            
            context = await self._browser.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
            )
            page = await context.new_page()

            # Navigate to the post
            logger.info(f"Navigating to: {url}")
            await page.goto(url, wait_until="networkidle", timeout=30000)
            
            # Wait for content to load
            await page.wait_for_timeout(3000)

            # Take screenshot
            screenshot_path = str(output_path / "post_screenshot.png")
            await page.screenshot(path=screenshot_path, full_page=True)
            metadata["screenshot"] = screenshot_path
            logger.info(f"Screenshot saved: {screenshot_path}")

            # Try to extract post text and comments based on platform
            if "twitter.com" in url or "x.com" in url:
                metadata = await self._scrape_twitter(page, metadata)
            elif "t.me" in url:
                metadata = await self._scrape_telegram(page, metadata)

            metadata["scrape_success"] = True

            await context.close()

        except Exception as e:
            logger.warning(f"Metadata scraping failed (non-fatal): {str(e)}")
            metadata["scrape_error"] = str(e)

        # Save metadata JSON
        metadata_path = str(output_path / "scrape_metadata.json")
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        return metadata

    async def _scrape_twitter(self, page, metadata: dict) -> dict:
        """Extract data from an X/Twitter post."""
        try:
            # Try to get the main tweet text
            tweet_selectors = [
                '[data-testid="tweetText"]',
                'article [lang]',
            ]
            for selector in tweet_selectors:
                elements = await page.query_selector_all(selector)
                if elements:
                    metadata["post_text"] = await elements[0].inner_text()
                    break

            # Try to get the author
            author_selectors = [
                '[data-testid="User-Name"]',
                'article a[role="link"] span',
            ]
            for selector in author_selectors:
                elements = await page.query_selector_all(selector)
                if elements:
                    metadata["post_author"] = await elements[0].inner_text()
                    break

            # Try to get reply comments (top 5)
            # Replies are typically subsequent tweet articles after the main one
            articles = await page.query_selector_all('article[data-testid="tweet"]')
            comments = []
            for article in articles[1:6]:  # Skip first (main tweet), get up to 5 replies
                try:
                    text_el = await article.query_selector('[data-testid="tweetText"]')
                    if text_el:
                        comment_text = await text_el.inner_text()
                        comments.append(comment_text)
                except Exception:
                    continue
            metadata["comments"] = comments

        except Exception as e:
            logger.warning(f"Twitter scraping partial failure: {e}")

        return metadata

    async def _scrape_telegram(self, page, metadata: dict) -> dict:
        """Extract data from a Telegram post."""
        try:
            # Telegram public post text
            text_selectors = [
                '.tgme_widget_message_text',
                '.js-message_text',
            ]
            for selector in text_selectors:
                elements = await page.query_selector_all(selector)
                if elements:
                    metadata["post_text"] = await elements[0].inner_text()
                    break

            # Author / channel name
            author_selectors = [
                '.tgme_widget_message_author',
                '.tgme_channel_info_header_title',
            ]
            for selector in author_selectors:
                elements = await page.query_selector_all(selector)
                if elements:
                    metadata["post_author"] = await elements[0].inner_text()
                    break

        except Exception as e:
            logger.warning(f"Telegram scraping partial failure: {e}")

        return metadata

    async def close(self):
        """Close the browser."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
