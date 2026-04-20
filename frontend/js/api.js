/**
 * THE VAULT — API Client
 * Handles all communication with the FastAPI backend.
 */

const API_BASE = '';  // Same origin

class VaultAPI {

    async request(method, path, body = null) {
        const opts = {
            method,
            headers: { 'Content-Type': 'application/json' },
        };
        if (body) {
            opts.body = JSON.stringify(body);
        }

        try {
            const response = await fetch(`${API_BASE}${path}`, opts);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || `HTTP ${response.status}`);
            }

            return data;
        } catch (err) {
            if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
                throw new Error('Cannot connect to The Vault server. Is it running?');
            }
            throw err;
        }
    }

    // ── Vault ──────────────────────────────────
    async createVault(url, scrapeMetadata = true) {
        return this.request('POST', '/api/vault', {
            url,
            scrape_metadata: scrapeMetadata,
        });
    }

    async getVaultStatus(vaultId) {
        return this.request('GET', `/api/vault/${vaultId}/status`);
    }

    // ── Archive ────────────────────────────────
    async getArchive({ limit = 20, offset = 0, platform = '', status = '', search = '' } = {}) {
        const params = new URLSearchParams();
        params.set('limit', limit);
        params.set('offset', offset);
        if (platform) params.set('platform', platform);
        if (status) params.set('status', status);
        if (search) params.set('search', search);

        return this.request('GET', `/api/archive?${params.toString()}`);
    }

    async getArchiveItem(vaultId) {
        return this.request('GET', `/api/archive/${vaultId}`);
    }

    async deleteArchiveItem(vaultId) {
        return this.request('DELETE', `/api/archive/${vaultId}`);
    }

    // ── Verify ─────────────────────────────────
    async verifyVault(vaultId) {
        return this.request('GET', `/api/verify/${vaultId}`);
    }

    // ── Health ─────────────────────────────────
    async healthCheck() {
        return this.request('GET', '/api/health');
    }
}

// Global API instance
const api = new VaultAPI();
