/**
 * THE VAULT — Main Application Controller
 * Manages navigation, vault operations, archive browsing, and verification.
 */

class VaultApp {
    constructor() {
        this.currentSection = 'vault';
        this.activeVaultId = null;
        this.pollInterval = null;
        this.archivePage = { offset: 0, limit: 20, total: 0 };
        this.searchDebounce = null;

        this.init();
    }

    // ══════════════════════════════════════════
    //  INITIALIZATION
    // ══════════════════════════════════════════

    init() {
        this.bindNavigation();
        this.bindVaultForm();
        this.bindArchiveControls();
        this.bindVerifyForm();
        this.bindURLDetection();
        this.checkHealth();
    }

    // ── Navigation ─────────────────────────────
    bindNavigation() {
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const section = btn.dataset.section;
                this.switchSection(section);
            });
        });
    }

    switchSection(section) {
        // Update nav buttons
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.section === section);
        });

        // Update sections
        document.querySelectorAll('.section').forEach(sec => {
            sec.classList.toggle('active', sec.id === `section-${section}`);
        });

        this.currentSection = section;

        // Load data for section
        if (section === 'archive') {
            this.loadArchive();
        }
    }

    // ── Health Check ───────────────────────────
    async checkHealth() {
        const dot = document.getElementById('status-dot');
        const text = document.getElementById('status-text');

        try {
            const health = await api.healthCheck();
            dot.className = 'status-dot online';
            text.textContent = health.pinata_configured ? 'Online • IPFS Ready' : 'Online • No Pinata Key';
        } catch {
            dot.className = 'status-dot offline';
            text.textContent = 'Offline';
        }
    }

    // ══════════════════════════════════════════
    //  VAULT FORM
    // ══════════════════════════════════════════

    bindVaultForm() {
        const form = document.getElementById('vault-form');
        form.addEventListener('submit', (e) => {
            e.preventDefault();
            this.submitVault();
        });
    }

    bindURLDetection() {
        const input = document.getElementById('vault-url');
        const badge = document.getElementById('platform-badge');
        const icon = document.getElementById('platform-icon');
        const name = document.getElementById('platform-name');

        input.addEventListener('input', () => {
            const url = input.value.trim().toLowerCase();

            if (url.includes('twitter.com') || url.includes('x.com')) {
                icon.textContent = '𝕏';
                name.textContent = 'X / Twitter';
                badge.style.display = 'flex';
            } else if (url.includes('t.me') || url.includes('telegram')) {
                icon.textContent = '✈️';
                name.textContent = 'Telegram';
                badge.style.display = 'flex';
            } else {
                badge.style.display = 'none';
            }
        });
    }

    async submitVault() {
        const urlInput = document.getElementById('vault-url');
        const scrapeCheckbox = document.getElementById('vault-scrape');
        const submitBtn = document.getElementById('vault-submit');

        const url = urlInput.value.trim();
        if (!url) return;

        // Disable form
        submitBtn.disabled = true;
        submitBtn.querySelector('.btn-text').textContent = 'Vaulting...';

        try {
            const result = await api.createVault(url, scrapeCheckbox.checked);

            showToast('success', 'Vault Initiated!', `ID: ${result.id} — ${result.message}`);

            // Show progress
            this.activeVaultId = result.id;
            this.showProgress(result.id);

            // Start polling
            this.startPolling(result.id);

            // Clear form
            urlInput.value = '';
            document.getElementById('platform-badge').style.display = 'none';

        } catch (err) {
            showToast('error', 'Vault Failed', err.message);
        } finally {
            submitBtn.disabled = false;
            submitBtn.querySelector('.btn-text').textContent = 'Vault It';
        }
    }

    // ── Progress Tracking ──────────────────────
    showProgress(vaultId) {
        const container = document.getElementById('vault-progress');
        const idSpan = document.getElementById('progress-vault-id');

        container.style.display = 'block';
        idSpan.textContent = `ID: ${vaultId}`;

        // Reset steps
        document.querySelectorAll('.progress-steps .step').forEach(step => {
            step.className = 'step';
        });
    }

    startPolling(vaultId) {
        if (this.pollInterval) clearInterval(this.pollInterval);

        this.pollInterval = setInterval(async () => {
            try {
                const vault = await api.getVaultStatus(vaultId);
                this.updateProgress(vault);

                if (vault.status === 'completed' || vault.status === 'failed') {
                    clearInterval(this.pollInterval);
                    this.pollInterval = null;

                    if (vault.status === 'completed') {
                        showToast('success', 'Vault Complete! 🎉', 
                            vault.ipfs_cid 
                                ? `Preserved on IPFS. CID: ${vault.ipfs_cid.substring(0, 20)}...`
                                : 'Video saved locally (no Pinata key configured).'
                        );
                    } else {
                        showToast('error', 'Vault Failed', vault.error_message || 'Unknown error');
                    }
                }
            } catch (err) {
                // Silently retry
            }
        }, 1500);
    }

    updateProgress(vault) {
        const statusOrder = [
            'pending', 'downloading', 'scraping_metadata', 
            'hashing', 'uploading_to_ipfs', 'completed'
        ];

        const currentIdx = statusOrder.indexOf(vault.status);
        const details = document.getElementById('progress-details');

        document.querySelectorAll('.progress-steps .step').forEach(step => {
            const stepName = step.dataset.step;
            const stepIdx = statusOrder.indexOf(stepName);

            step.className = 'step';

            if (vault.status === 'failed') {
                if (stepIdx <= currentIdx) step.classList.add('failed');
            } else if (stepIdx < currentIdx) {
                step.classList.add('done');
            } else if (stepIdx === currentIdx) {
                step.classList.add('active');
            }
        });

        // Update details
        let detailText = '';
        if (vault.title) detailText += `Title: ${vault.title}`;
        if (vault.sha256_hash) detailText += ` | Hash: ${vault.sha256_hash.substring(0, 16)}...`;
        if (vault.ipfs_cid) detailText += ` | CID: ${vault.ipfs_cid.substring(0, 20)}...`;
        if (vault.error_message) detailText = `Error: ${vault.error_message}`;
        details.textContent = detailText || `Status: ${vault.status.replace(/_/g, ' ')}`;
    }

    // ══════════════════════════════════════════
    //  ARCHIVE
    // ══════════════════════════════════════════

    bindArchiveControls() {
        // Search
        document.getElementById('archive-search').addEventListener('input', () => {
            clearTimeout(this.searchDebounce);
            this.searchDebounce = setTimeout(() => {
                this.archivePage.offset = 0;
                this.loadArchive();
            }, 400);
        });

        // Filters
        document.getElementById('filter-platform').addEventListener('change', () => {
            this.archivePage.offset = 0;
            this.loadArchive();
        });
        document.getElementById('filter-status').addEventListener('change', () => {
            this.archivePage.offset = 0;
            this.loadArchive();
        });

        // Pagination
        document.getElementById('page-prev').addEventListener('click', () => {
            if (this.archivePage.offset > 0) {
                this.archivePage.offset -= this.archivePage.limit;
                this.loadArchive();
            }
        });
        document.getElementById('page-next').addEventListener('click', () => {
            if (this.archivePage.offset + this.archivePage.limit < this.archivePage.total) {
                this.archivePage.offset += this.archivePage.limit;
                this.loadArchive();
            }
        });
    }

    async loadArchive() {
        const grid = document.getElementById('archive-grid');
        const empty = document.getElementById('archive-empty');
        const pagination = document.getElementById('pagination');

        try {
            const data = await api.getArchive({
                limit: this.archivePage.limit,
                offset: this.archivePage.offset,
                platform: document.getElementById('filter-platform').value,
                status: document.getElementById('filter-status').value,
                search: document.getElementById('archive-search').value,
            });

            this.archivePage.total = data.total;

            grid.innerHTML = '';

            if (data.records.length === 0) {
                empty.style.display = 'block';
                pagination.style.display = 'none';
                return;
            }

            empty.style.display = 'none';

            data.records.forEach((record, i) => {
                const card = Components.archiveCard(record);
                card.style.animationDelay = `${i * 0.05}s`;
                grid.appendChild(card);
            });

            // Pagination
            if (data.total > this.archivePage.limit) {
                pagination.style.display = 'flex';
                const currentPage = Math.floor(this.archivePage.offset / this.archivePage.limit) + 1;
                const totalPages = Math.ceil(data.total / this.archivePage.limit);
                document.getElementById('page-info').textContent = `Page ${currentPage} of ${totalPages}`;
                document.getElementById('page-prev').disabled = this.archivePage.offset === 0;
                document.getElementById('page-next').disabled = 
                    this.archivePage.offset + this.archivePage.limit >= data.total;
            } else {
                pagination.style.display = 'none';
            }

        } catch (err) {
            showToast('error', 'Load Failed', err.message);
        }
    }

    async deleteVault(vaultId) {
        if (!confirm(`Remove vault ${vaultId} from local index?\n\nIPFS content will remain on the network.`)) {
            return;
        }

        try {
            await api.deleteArchiveItem(vaultId);
            showToast('info', 'Removed', `Vault ${vaultId} removed from local index.`);
            this.loadArchive();
        } catch (err) {
            showToast('error', 'Delete Failed', err.message);
        }
    }

    // ══════════════════════════════════════════
    //  VERIFY
    // ══════════════════════════════════════════

    bindVerifyForm() {
        document.getElementById('verify-submit').addEventListener('click', () => {
            this.submitVerify();
        });

        // Enter key
        document.getElementById('verify-id').addEventListener('keydown', (e) => {
            if (e.key === 'Enter') this.submitVerify();
        });
    }

    async submitVerify() {
        const input = document.getElementById('verify-id');
        const resultDiv = document.getElementById('verify-result');
        const vaultId = input.value.trim();

        if (!vaultId) return;

        try {
            const result = await api.verifyVault(vaultId);
            resultDiv.style.display = 'block';
            resultDiv.innerHTML = Components.verifyResult(result);
        } catch (err) {
            resultDiv.style.display = 'block';
            resultDiv.innerHTML = Components.verifyResult({
                id: vaultId,
                original_hash: '',
                current_hash: null,
                is_verified: false,
                message: err.message,
            });
        }
    }

    verifyFromCard(vaultId) {
        this.switchSection('verify');
        document.getElementById('verify-id').value = vaultId;
        this.submitVerify();
    }
}

// ── Toast Helper ───────────────────────────
function showToast(type, title, message) {
    const container = document.getElementById('toast-container');
    const toast = Components.toast(type, title, message);
    container.appendChild(toast);

    // Auto remove after 5s
    setTimeout(() => {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 300);
    }, 5000);
}

// ── Initialize App ─────────────────────────
const app = new VaultApp();
