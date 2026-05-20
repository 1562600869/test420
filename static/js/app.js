const App = {
    state: {
        currentUser: null,
        userId: null,
        userColor: null,
        documents: [],
        currentDocId: null,
        currentDoc: null,
        version: 0,
        content: '',
        pendingOps: [],
        acknowledged: true,
        lastEventId: -1,
        remoteCursors: {},
        pollInterval: null,
        isConnected: true,
        offlineOps: [],
        isOffline: false
    },

    colors: [
        '#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6',
        '#1abc9c', '#e67e22', '#34495e', '#d35400', '#16a085'
    ],

    init() {
        this.generateUserId();
        this.loadUserInfo();
        this.bindEvents();
        this.loadDocuments();
        this.startPolling();
        this.updateConnectionStatus();
    },

    generateUserId() {
        const stored = localStorage.getItem('ot_user_id');
        if (stored) {
            this.state.userId = stored;
        } else {
            this.state.userId = 'user_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('ot_user_id', this.state.userId);
        }
        const colorIndex = Math.abs(this.hashCode(this.state.userId)) % this.colors.length;
        this.state.userColor = this.colors[colorIndex];
        document.getElementById('userColor').style.background = this.state.userColor;
    },

    hashCode(str) {
        let hash = 0;
        for (let i = 0; i < str.length; i++) {
            const char = str.charCodeAt(i);
            hash = ((hash << 5) - hash) + char;
            hash = hash & hash;
        }
        return hash;
    },

    loadUserInfo() {
        const storedName = localStorage.getItem('ot_user_name');
        if (storedName) {
            this.state.currentUser = storedName;
            document.getElementById('userName').value = storedName;
        } else {
            this.state.currentUser = '用户' + Math.floor(Math.random() * 10000);
            document.getElementById('userName').value = this.state.currentUser;
            localStorage.setItem('ot_user_name', this.state.currentUser);
        }
    },

    bindEvents() {
        document.getElementById('userName').addEventListener('change', (e) => {
            this.state.currentUser = e.target.value || 'Anonymous';
            localStorage.setItem('ot_user_name', this.state.currentUser);
            this.sendCursorUpdate();
        });

        document.getElementById('createDocBtn').addEventListener('click', () => {
            document.getElementById('createModal').style.display = 'flex';
            document.getElementById('newDocName').value = '';
            setTimeout(() => document.getElementById('newDocName').focus(), 100);
        });

        document.getElementById('closeCreateBtn').addEventListener('click', () => {
            document.getElementById('createModal').style.display = 'none';
        });

        document.getElementById('confirmCreateBtn').addEventListener('click', () => {
            this.createDocument();
        });

        document.getElementById('newDocName').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.createDocument();
            }
        });

        document.getElementById('backBtn').addEventListener('click', () => {
            this.closeDocument();
        });

        document.getElementById('deleteDocBtn').addEventListener('click', () => {
            if (confirm('确定要删除这个文档吗？此操作不可恢复。')) {
                this.deleteDocument(this.state.currentDocId);
            }
        });

        document.getElementById('docTitle').addEventListener('change', (e) => {
            this.renameDocument(this.state.currentDocId, e.target.value);
        });

        document.getElementById('historyBtn').addEventListener('click', () => {
            this.showHistory();
        });

        document.getElementById('closeHistoryBtn').addEventListener('click', () => {
            document.getElementById('historyModal').style.display = 'none';
        });

        const editor = document.getElementById('editor');
        editor.addEventListener('input', (e) => {
            this.handleInput(e);
        });

        editor.addEventListener('keyup', () => {
            this.sendCursorUpdate();
        });

        editor.addEventListener('click', () => {
            this.sendCursorUpdate();
        });

        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    modal.style.display = 'none';
                }
            });
        });
    },

    async loadDocuments() {
        try {
            const response = await fetch('/api/documents');
            const data = await response.json();
            this.state.documents = data.documents || [];
            this.renderDocumentList();
        } catch (e) {
            console.error('Failed to load documents:', e);
        }
    },

    renderDocumentList() {
        const container = document.getElementById('documentList');
        if (this.state.documents.length === 0) {
            container.innerHTML = '<div class="empty-state">暂无文档<br>点击上方按钮创建</div>';
            return;
        }

        container.innerHTML = this.state.documents.map(doc => {
            const userDots = (doc.users || []).slice(0, 5).map(uid => {
                const colorIndex = Math.abs(this.hashCode(uid)) % this.colors.length;
                return `<span class="user-dot" style="background: ${this.colors[colorIndex]}"></span>`;
            }).join('');

            return `
                <div class="document-item ${doc.id === this.state.currentDocId ? 'active' : ''}" 
                     data-id="${doc.id}" onclick="App.openDocument('${doc.id}')">
                    <div class="doc-name">${this.escapeHtml(doc.name)}</div>
                    <div class="doc-meta">
                        <span>v${doc.version}</span>
                        <span class="doc-users">${userDots}</span>
                    </div>
                </div>
            `;
        }).join('');
    },

    async createDocument() {
        const name = document.getElementById('newDocName').value.trim() || '未命名文档';
        try {
            const response = await fetch('/api/documents', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name })
            });
            const data = await response.json();
            document.getElementById('createModal').style.display = 'none';
            await this.loadDocuments();
            this.openDocument(data.id);
        } catch (e) {
            console.error('Failed to create document:', e);
            alert('创建文档失败');
        }
    },

    async deleteDocument(docId) {
        try {
            await fetch(`/api/document/${docId}`, {
                method: 'DELETE'
            });
            this.closeDocument();
            await this.loadDocuments();
        } catch (e) {
            console.error('Failed to delete document:', e);
            alert('删除文档失败');
        }
    },

    async renameDocument(docId, name) {
        try {
            await fetch(`/api/document/${docId}/rename`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name })
            });
            await this.loadDocuments();
        } catch (e) {
            console.error('Failed to rename document:', e);
        }
    },

    async openDocument(docId) {
        try {
            const response = await fetch(`/api/document/${docId}`);
            const data = await response.json();
            if (data.error) {
                alert(data.error);
                return;
            }

            this.state.currentDocId = docId;
            this.state.currentDoc = data;
            this.state.version = data.version;
            this.state.content = data.content;
            this.state.pendingOps = [];
            this.state.acknowledged = true;
            this.state.lastEventId = -1;
            this.state.remoteCursors = {};

            document.getElementById('welcomeView').style.display = 'none';
            document.getElementById('editorView').style.display = 'flex';
            document.getElementById('docTitle').value = data.name;
            document.getElementById('versionInfo').textContent = `版本: ${data.version}`;

            const editor = document.getElementById('editor');
            editor.value = data.content;
            editor.focus();

            this.renderDocumentList();
            this.sendCursorUpdate();
        } catch (e) {
            console.error('Failed to open document:', e);
            alert('打开文档失败');
        }
    },

    closeDocument() {
        this.state.currentDocId = null;
        this.state.currentDoc = null;
        this.state.remoteCursors = {};
        document.getElementById('welcomeView').style.display = 'flex';
        document.getElementById('editorView').style.display = 'none';
        this.renderRemoteCursors();
        this.renderDocumentList();
    },

    handleInput(e) {
        if (!this.state.currentDocId) return;

        const editor = e.target;
        const newContent = editor.value;
        const oldContent = this.state.content;

        const ops = this.computeOperations(oldContent, newContent);
        if (ops.length === 0) return;

        this.state.content = newContent;

        ops.forEach(op => {
            this.state.pendingOps.push(op);
            for (const uid in this.state.remoteCursors) {
                this.state.remoteCursors[uid] = OT.transformCursor(this.state.remoteCursors[uid], op);
            }
        });

        this.renderRemoteCursors();

        if (this.state.acknowledged && !this.state.isOffline) {
            this.sendOperations();
        } else if (this.state.isOffline) {
            this.state.offlineOps.push(...ops);
        }
    },

    computeOperations(oldStr, newStr) {
        const ops = [];
        let i = 0;
        let j = 0;

        while (i < oldStr.length && j < newStr.length && oldStr[i] === newStr[j]) {
            i++;
            j++;
        }

        let oldEnd = oldStr.length - 1;
        let newEnd = newStr.length - 1;
        while (oldEnd > i && newEnd > j && oldStr[oldEnd] === newStr[newEnd]) {
            oldEnd--;
            newEnd--;
        }

        const deleteLen = oldEnd - i + 1;
        if (deleteLen > 0) {
            ops.push(OT.createDelete(i, deleteLen));
        }

        const insertText = newStr.slice(j, newEnd + 1);
        if (insertText.length > 0) {
            ops.push(OT.createInsert(i, insertText));
        }

        return ops;
    },

    async sendOperations() {
        if (this.state.pendingOps.length === 0) {
            this.state.acknowledged = true;
            return;
        }

        this.state.acknowledged = false;
        const ops = this.state.pendingOps.slice();
        const version = this.state.version;

        try {
            const response = await fetch('/api/operations', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    doc_id: this.state.currentDocId,
                    client_id: this.state.userId,
                    version: version,
                    operations: ops
                })
            });

            const data = await response.json();
            if (data.success) {
                this.state.version = data.version;
                this.state.content = data.content;
                this.state.pendingOps = this.state.pendingOps.slice(ops.length);
                document.getElementById('versionInfo').textContent = `版本: ${data.version}`;
                this.state.acknowledged = true;

                if (this.state.pendingOps.length > 0) {
                    this.sendOperations();
                }
            }
        } catch (e) {
            console.error('Failed to send operations:', e);
            this.state.isOffline = true;
            this.state.offlineOps.push(...ops);
            this.updateConnectionStatus();
        }
    },

    sendCursorUpdate() {
        if (!this.state.currentDocId) return;

        const editor = document.getElementById('editor');
        const position = editor.selectionStart;

        fetch('/api/cursor', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                doc_id: this.state.currentDocId,
                user_id: this.state.userId,
                user_name: this.state.currentUser,
                position: position,
                color: this.state.userColor
            })
        }).catch(() => {});
    },

    startPolling() {
        this.poll();
        setInterval(() => this.poll(), 500);
        setInterval(() => this.loadDocuments(), 2000);
    },

    async poll() {
        if (!this.state.currentDocId) return;

        try {
            const response = await fetch(
                `/api/poll?client_id=${this.state.userId}&doc_id=${this.state.currentDocId}&last_event_id=${this.state.lastEventId}`
            );
            const data = await response.json();

            if (this.state.isOffline) {
                this.state.isOffline = false;
                this.updateConnectionStatus();
                this.syncOfflineOps();
            }

            if (data.events && data.events.length > 0) {
                this.handleEvents(data.events);
            }
        } catch (e) {
            this.state.isOffline = true;
            this.updateConnectionStatus();
        }
    },

    updateConnectionStatus() {
        const statusEl = document.getElementById('connectionStatus');
        if (this.state.isOffline) {
            statusEl.textContent = '● 离线';
            statusEl.className = 'status disconnected';
        } else {
            statusEl.textContent = '● 已连接';
            statusEl.className = 'status connected';
        }
    },

    async syncOfflineOps() {
        if (this.state.offlineOps.length === 0) return;

        const ops = this.state.offlineOps.slice();
        this.state.offlineOps = [];

        try {
            const response = await fetch('/api/operations', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    doc_id: this.state.currentDocId,
                    client_id: this.state.userId,
                    version: this.state.version,
                    operations: ops
                })
            });

            const data = await response.json();
            if (data.success) {
                this.state.version = data.version;
                this.state.content = data.content;
                document.getElementById('editor').value = data.content;
                document.getElementById('versionInfo').textContent = `版本: ${data.version}`;
            }
        } catch (e) {
            console.error('Failed to sync offline ops:', e);
            this.state.offlineOps.unshift(...ops);
        }
    },

    handleEvents(events) {
        for (const event of events) {
            if (event.event_id > this.state.lastEventId) {
                this.state.lastEventId = event.event_id;
            }

            switch (event.type) {
                case 'operation':
                    if (event.client_id !== this.state.userId) {
                        this.applyRemoteOperation(event.operation);
                    }
                    break;
                case 'cursor_update':
                    if (event.cursor.user_id !== this.state.userId) {
                        this.state.remoteCursors[event.cursor.user_id] = event.cursor;
                        this.renderRemoteCursors();
                        this.renderUsersList();
                    }
                    break;
                case 'rollback':
                    this.handleRollback(event);
                    break;
                case 'document_renamed':
                    if (event.doc_id === this.state.currentDocId) {
                        document.getElementById('docTitle').value = event.name;
                    }
                    this.loadDocuments();
                    break;
            }
        }
    },

    applyRemoteOperation(op) {
        const editor = document.getElementById('editor');
        const selectionStart = editor.selectionStart;
        const selectionEnd = editor.selectionEnd;

        this.state.content = OT.applyOp(this.state.content, op);

        if (!this.state.acknowledged) {
            this.state.pendingOps = this.state.pendingOps.map(o => OT.transformOp(op, o));
        }

        for (const uid in this.state.remoteCursors) {
            this.state.remoteCursors[uid] = OT.transformCursor(this.state.remoteCursors[uid], op);
        }

        editor.value = this.state.content;

        const newStart = this.transformPosition(selectionStart, op);
        const newEnd = this.transformPosition(selectionEnd, op);
        editor.setSelectionRange(newStart, newEnd);

        this.state.version++;
        document.getElementById('versionInfo').textContent = `版本: ${this.state.version}`;

        this.renderRemoteCursors();
    },

    transformPosition(pos, op) {
        if (op.type === 'insert') {
            if (pos >= op.position) {
                return pos + op.text.length;
            }
        } else if (op.type === 'delete') {
            if (pos >= op.position + op.length) {
                return pos - op.length;
            } else if (pos > op.position && pos < op.position + op.length) {
                return op.position;
            }
        }
        return pos;
    },

    handleRollback(event) {
        this.state.version = event.version;
        this.state.content = event.content;
        this.state.pendingOps = [];
        document.getElementById('editor').value = event.content;
        document.getElementById('versionInfo').textContent = `版本: ${event.version}`;
    },

    renderRemoteCursors() {
        const layer = document.getElementById('cursorsLayer');
        const editor = document.getElementById('editor');

        layer.innerHTML = '';

        if (!this.state.currentDocId) return;

        const editorRect = editor.getBoundingClientRect();
        const lineHeight = 28.8;
        const charWidth = 9.6;
        const paddingLeft = 24;
        const paddingTop = 24;

        for (const uid in this.state.remoteCursors) {
            const cursor = this.state.remoteCursors[uid];
            const text = this.state.content.slice(0, cursor.position);
            const lines = text.split('\n');
            const lineIndex = lines.length - 1;
            const colIndex = lines[lines.length - 1].length;

            const x = paddingLeft + colIndex * charWidth;
            const y = paddingTop + lineIndex * lineHeight - editor.scrollTop;

            if (y < -20 || y > editorRect.height) continue;

            const cursorEl = document.createElement('div');
            cursorEl.className = 'remote-cursor';
            cursorEl.style.background = cursor.color;
            cursorEl.style.left = x + 'px';
            cursorEl.style.top = y + 'px';

            const label = document.createElement('div');
            label.className = 'remote-cursor-label';
            label.style.background = cursor.color;
            label.textContent = cursor.user_name;
            cursorEl.appendChild(label);

            layer.appendChild(cursorEl);
        }
    },

    renderUsersList() {
        const container = document.getElementById('usersList');
        const users = [{
            id: this.state.userId,
            name: this.state.currentUser,
            color: this.state.userColor,
            isSelf: true
        }];

        for (const uid in this.state.remoteCursors) {
            const cursor = this.state.remoteCursors[uid];
            users.push({
                id: uid,
                name: cursor.user_name,
                color: cursor.color,
                isSelf: false
            });
        }

        container.innerHTML = users.map(u => `
            <div class="user-item">
                <span class="color-dot" style="background: ${u.color}"></span>
                <span>${this.escapeHtml(u.name)}${u.isSelf ? ' (你)' : ''}</span>
            </div>
        `).join('');
    },

    async showHistory() {
        if (!this.state.currentDocId) return;

        try {
            const response = await fetch(`/api/document/${this.state.currentDocId}`);
            const data = await response.json();

            const history = data.history || [];
            const container = document.getElementById('historyList');

            if (history.length === 0) {
                container.innerHTML = '<div class="empty-state">暂无历史记录</div>';
            } else {
                let content = '';
                const reversed = [...history].reverse();
                container.innerHTML = reversed.map((h, idx) => {
                    const version = history.length - idx;
                    const op = h.operation;
                    let opDesc = '';
                    if (op.type === 'insert') {
                        opDesc = `插入 "${op.text.slice(0, 30)}${op.text.length > 30 ? '...' : ''}"`;
                    } else {
                        opDesc = `删除 ${op.length} 个字符`;
                    }
                    content += `<div class="history-item" onclick="App.rollbackToVersion(${version})">
                        <div class="history-version">
                            版本 ${version}
                            <button class="rollback-btn" onclick="event.stopPropagation(); App.rollbackToVersion(${version})">回滚到此版本</button>
                        </div>
                        <div class="history-op">${opDesc}</div>
                        <div class="history-meta">${new Date(h.timestamp).toLocaleString()}</div>
                    </div>`;
                    return content;
                }).join('');
            }

            document.getElementById('historyModal').style.display = 'flex';
        } catch (e) {
            console.error('Failed to load history:', e);
        }
    },

    async rollbackToVersion(version) {
        if (!confirm(`确定要回滚到版本 ${version} 吗？当前修改将会丢失。`)) return;

        try {
            const response = await fetch('/api/rollback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    doc_id: this.state.currentDocId,
                    version: version
                })
            });

            const data = await response.json();
            if (data.success) {
                document.getElementById('historyModal').style.display = 'none';
            }
        } catch (e) {
            console.error('Failed to rollback:', e);
            alert('回滚失败');
        }
    },

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};

document.addEventListener('DOMContentLoaded', () => {
    App.init();
});
