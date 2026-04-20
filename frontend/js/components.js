/**
 * THE VAULT — UI Components
 * Reusable component renderers for the dashboard.
 */

const Components = {

    // ── Archive Card ───────────────────────────
    archiveCard(record) {
        const card = document.createElement('div');
        card.className = 'archive-card';
        card.dataset.id = record.id;

        const platformIcon = record.platform === 'twitter' ? '𝕏' : '✈️';
        const platformName = record.platform === 'twitter' ? 'X / Twitter' : 'Telegram';
        const statusLabel = record.status.replace(/_/g, ' ');
        const title = record.title || 'Untitled';
        const date = record.created_at ? new Date(record.created_at).toLocaleDateString('en-IN', {
            day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'
        }) : '—';
        const fileSize = record.file_size ? this.formatBytes(record.file_size) : '—';

        let cidSection = '';
        if (record.ipfs_cid) {
            cidSection = `
                <div class="card-cid" onclick="navigator.clipboard.writeText('${record.ipfs_cid}'); showToast('info', 'Copied!', 'CID copied to clipboard')" title="Click to copy CID">
                    <span class="cid-label">CID:</span>
                    <span>${record.ipfs_cid.substring(0, 20)}...${record.ipfs_cid.substring(record.ipfs_cid.length - 8)}</span>
                </div>
            `;
        }

        let actionsHTML = '';
        if (record.status === 'completed') {
            actionsHTML = `
                <div class="card-actions">
                    ${record.ipfs_url ? `<a href="${record.ipfs_url}" target="_blank" class="card-action-btn primary">🌐 View on IPFS</a>` : ''}
                    <button class="card-action-btn primary" onclick="app.verifyFromCard('${record.id}')">🔍 Verify</button>
                    <button class="card-action-btn danger" onclick="app.deleteVault('${record.id}')">🗑️ Remove</button>
                </div>
            `;
        } else if (record.status === 'failed') {
            actionsHTML = `
                <div class="card-actions">
                    <button class="card-action-btn danger" onclick="app.deleteVault('${record.id}')">🗑️ Remove</button>
                </div>
            `;
        }
        let videoHTML = '';
        if (record.file_path && record.status === 'completed') {
            // Converts '..\downloads\vault_id\file.mp4' format to '/downloads/vault_id/file.mp4'
            let localUrl = record.file_path;
            if (localUrl.includes('downloads')) {
               const parts = localUrl.split(/[/\\]/);
               const idx = parts.indexOf('downloads');
               if (idx !== -1) {
                   localUrl = '/' + parts.slice(idx).join('/');
               }
            } else {
               localUrl = '/' + localUrl.replace(/\\/g, '/');
            }
            videoHTML = `
                <div class="card-video-container">
                    <video controls preload="metadata" src="${localUrl}">
                        Your browser does not support HTML video.
                    </video>
                </div>
            `;
        }

        card.innerHTML = `
            <div class="card-header">
                <span class="card-platform">${platformIcon} ${platformName}</span>
                <span class="card-status ${record.status}">${statusLabel}</span>
            </div>
            ${videoHTML}
            <div class="card-title">${this.escapeHtml(title)}</div>
            <div class="card-meta">
                <div class="card-meta-item">
                    <span class="label">ID</span>
                    <span class="value">${record.id}</span>
                </div>
                <div class="card-meta-item">
                    <span class="label">Date</span>
                    <span class="value">${date}</span>
                </div>
                <div class="card-meta-item">
                    <span class="label">Size</span>
                    <span class="value">${fileSize}</span>
                </div>
                ${record.sha256_hash ? `
                <div class="card-meta-item">
                    <span class="label">Hash</span>
                    <span class="value">${record.sha256_hash.substring(0, 16)}...</span>
                </div>
                ` : ''}
                ${record.error_message ? `
                <div class="card-meta-item">
                    <span class="label" style="color: var(--accent-red)">Error</span>
                    <span class="value" style="color: var(--accent-red)">${this.escapeHtml(record.error_message).substring(0, 100)}</span>
                </div>
                ` : ''}
            </div>
            ${cidSection}
            ${actionsHTML}
        `;

        return card;
    },

    // ── Verify Result ──────────────────────────
    verifyResult(result) {
        const statusClass = result.is_verified ? 'verified' : 'failed';
        const statusIcon = result.is_verified ? '✅' : '⚠️';

        let detailsHTML = '';
        if (result.original_hash) {
            detailsHTML += `
                <div class="verify-detail-row">
                    <span class="verify-detail-label">Original Hash</span>
                    <span class="verify-detail-value">${result.original_hash}</span>
                </div>
            `;
        }
        if (result.current_hash) {
            detailsHTML += `
                <div class="verify-detail-row">
                    <span class="verify-detail-label">Current Hash</span>
                    <span class="verify-detail-value">${result.current_hash}</span>
                </div>
            `;
        }

        return `
            <div class="verify-status ${statusClass}">
                ${statusIcon} ${result.message}
            </div>
            <div class="verify-details">
                <div class="verify-detail-row">
                    <span class="verify-detail-label">Vault ID</span>
                    <span class="verify-detail-value">${result.id}</span>
                </div>
                ${detailsHTML}
            </div>
        `;
    },

    // ── Toast Notification ─────────────────────
    toast(type, title, message) {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;

        const icons = {
            success: '✅',
            error: '❌',
            info: 'ℹ️',
            warning: '⚠️',
        };

        toast.innerHTML = `
            <span class="toast-icon">${icons[type] || 'ℹ️'}</span>
            <div class="toast-content">
                <div class="toast-title">${this.escapeHtml(title)}</div>
                <div class="toast-message">${this.escapeHtml(message)}</div>
            </div>
        `;

        toast.addEventListener('click', () => {
            toast.classList.add('removing');
            setTimeout(() => toast.remove(), 300);
        });

        return toast;
    },

    // ── Helpers ────────────────────────────────
    formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return (bytes / Math.pow(k, i)).toFixed(1) + ' ' + sizes[i];
    },

    escapeHtml(str) {
        if (!str) return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    },
};
