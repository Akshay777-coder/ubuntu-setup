#!/usr/bin/env python3
"""
Java IDE Backend for Termux
Real-time Java compilation and execution with error handling
"""

from flask import Flask, render_template_string, request, jsonify
from flask_cors import CORS
import subprocess
import os
import tempfile
import shutil
from datetime import datetime
import json

app = Flask(__name__)
CORS(app)

# Create working directory for Java files
WORK_DIR = os.path.expanduser('~/java_ide/temp_files')
os.makedirs(WORK_DIR, exist_ok=True)

# HTML Template for Web Interface
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Java IDE - Termux</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            background: #1a1a1a;
            color: #e0e0e0;
            font-family: 'Consolas', 'Monaco', monospace;
            overflow: hidden;
        }

        .app {
            display: flex;
            height: 100vh;
            flex-direction: column;
        }

        /* ===== HEADER ===== */
        .header {
            background: #0d47a1;
            padding: 6px 8px;
            border-bottom: 2px solid #1565c0;
            display: flex;
            justify-content: space-between;
            align-items: center;
            min-height: 40px;
            flex-shrink: 0;
            gap: 6px;
            overflow: hidden;
        }

        .header-left {
            display: flex;
            align-items: center;
            gap: 6px;
            min-width: 0;
            overflow: hidden;
        }

        .header h1 {
            font-size: 13px;
            font-weight: bold;
            letter-spacing: 0.5px;
            white-space: nowrap;
        }

        .header-info {
            font-size: 9px;
            color: #b3e5fc;
            white-space: nowrap;
            display: none;
        }

        .header-buttons {
            display: flex;
            gap: 4px;
            flex-shrink: 0;
        }

        .header-buttons button {
            width: 30px;
            height: 30px;
            padding: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 15px;
            border-radius: 4px;
            flex-shrink: 0;
        }

        .header-buttons button .btn-label {
            display: none;
        }

        @media (min-width: 560px) {
            .header-info {
                display: block;
            }
            .header-buttons button {
                width: auto;
                height: auto;
                padding: 6px 12px;
                font-size: 11px;
                gap: 4px;
            }
            .header-buttons button .btn-label {
                display: inline;
            }
        }

        /* ===== MAIN BODY: sidebar + editor/output ===== */
        .body-row {
            display: flex;
            flex: 1;
            overflow: hidden;
        }

        /* ===== SIDEBAR ===== */
        .sidebar {
            width: 220px;
            min-width: 220px;
            background: #171717;
            border-right: 2px solid #2a2a2a;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }

        .sidebar.collapsed {
            width: 0;
            min-width: 0;
            border-right: none;
        }

        .sidebar-header {
            padding: 8px 10px;
            font-size: 11px;
            font-weight: bold;
            color: #64b5f6;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #2a2a2a;
            white-space: nowrap;
        }

        .sidebar-actions {
            display: flex;
            gap: 4px;
        }

        .icon-btn {
            background: transparent;
            border: none;
            color: #90caf9;
            font-size: 14px;
            cursor: pointer;
            padding: 2px 5px;
            border-radius: 3px;
            line-height: 1;
        }

        #sidebarToggle {
            width: 30px;
            height: 30px;
            font-size: 16px;
            flex-shrink: 0;
        }

        .icon-btn:hover {
            background: #2a2a2a;
        }

        .tree {
            flex: 1;
            overflow-y: auto;
            padding: 6px 0;
            font-size: 12.5px;
        }

        .tree-empty {
            color: #666;
            font-size: 11px;
            padding: 10px 12px;
            line-height: 1.5;
        }

        .tree-node {
            user-select: none;
        }

        .tree-row {
            display: flex;
            align-items: center;
            padding: 4px 8px;
            cursor: pointer;
            white-space: nowrap;
            gap: 4px;
            border-radius: 3px;
            margin: 0 4px;
        }

        .tree-row:hover {
            background: #232323;
        }

        .tree-row.active {
            background: #0d47a1;
            color: #fff;
        }

        .tree-row .caret {
            width: 12px;
            display: inline-block;
            color: #888;
            font-size: 10px;
            transition: transform 0.15s;
        }

        .tree-row .caret.open {
            transform: rotate(90deg);
        }

        .tree-row .icon {
            font-size: 12px;
        }

        .tree-children {
            display: none;
        }

        .tree-children.open {
            display: block;
        }

        .tree-indent {
            display: inline-block;
        }

        .tree-row-input {
            background: #2a2a2a;
            border: 1px solid #0d47a1;
            color: #fff;
            font-family: monospace;
            font-size: 12px;
            padding: 2px 4px;
            border-radius: 2px;
            outline: none;
            width: 120px;
        }

        /* ===== EDITOR / OUTPUT AREA ===== */
        .main-content {
            display: flex;
            flex: 1;
            overflow: hidden;
            flex-direction: column;
            min-width: 0;
        }

        /* ===== TABS ===== */
        .tabs {
            display: flex;
            background: #161616;
            border-bottom: 1px solid #2a2a2a;
            overflow-x: auto;
            flex-shrink: 0;
        }

        .tabs::-webkit-scrollbar {
            height: 4px;
        }

        .tab {
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 7px 10px;
            font-size: 12px;
            border-right: 1px solid #2a2a2a;
            background: #1a1a1a;
            color: #999;
            cursor: pointer;
            white-space: nowrap;
            flex-shrink: 0;
        }

        .tab.active {
            background: #1e1e1e;
            color: #e0e0e0;
            border-bottom: 2px solid #43a047;
        }

        .tab .dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #ff9800;
            display: none;
        }

        .tab.dirty .dot {
            display: inline-block;
        }

        .tab .close-x {
            color: #777;
            font-size: 13px;
            padding: 0 2px;
        }

        .tab .close-x:hover {
            color: #fff;
        }

        .no-tabs-msg {
            padding: 8px 12px;
            font-size: 12px;
            color: #666;
        }

        .editor-section {
            height: 65%;
            display: flex;
            flex-direction: column;
            border-bottom: 2px solid #333;
            flex-shrink: 0;
            min-height: 0;
        }

        .output-section {
            height: 35%;
            display: flex;
            flex-direction: column;
            background: #121212;
            overflow: hidden;
        }

        .section-title {
            background: #1e1e1e;
            padding: 8px 12px;
            border-bottom: 1px solid #333;
            font-size: 12px;
            font-weight: bold;
            color: #64b5f6;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            white-space: nowrap;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .editor-wrapper {
            flex: 1;
            display: flex;
            overflow: hidden;
            background: #1e1e1e;
            min-height: 0;
        }

        #lineNumbers {
            padding: 12px 8px 12px 12px;
            background: #1a1a1a;
            color: #5a5a5a;
            text-align: right;
            font-family: 'Consolas', monospace;
            font-size: 13px;
            line-height: 1.5;
            user-select: none;
            overflow: hidden;
            white-space: pre;
        }

        #codeEditor {
            flex: 1;
            padding: 12px;
            background: #1e1e1e;
            color: #e0e0e0;
            border: none;
            resize: none;
            font-family: 'Consolas', monospace;
            font-size: 13px;
            line-height: 1.5;
            outline: none;
            overflow-y: auto;
            tab-size: 4;
            white-space: pre;
        }

        #codeEditor::selection {
            background: #0d47a1;
            color: #fff;
        }

        #codeEditor:disabled {
            color: #555;
        }

        #output {
            flex: 1;
            padding: 12px;
            background: #0a0a0a;
            overflow-y: auto;
            font-size: 12px;
            line-height: 1.4;
            border: none;
        }

        .output-line {
            margin: 2px 0;
            padding: 1px 0;
            white-space: pre-wrap;
            word-break: break-word;
        }

        .output-error { color: #ff5252; }
        .output-success { color: #81c784; }
        .output-info { color: #64b5f6; }
        .output-warning { color: #ffb74d; }

        .output-controls {
            background: #1e1e1e;
            padding: 8px 12px;
            display: flex;
            gap: 6px;
            border-top: 1px solid #333;
            flex-wrap: wrap;
            align-items: center;
        }

        button {
            padding: 6px 12px;
            background: #0d47a1;
            color: #fff;
            border: 1px solid #1565c0;
            border-radius: 3px;
            cursor: pointer;
            font-family: monospace;
            font-size: 11px;
            font-weight: bold;
            transition: all 0.2s;
            white-space: nowrap;
        }

        button:hover {
            background: #1565c0;
            border-color: #42a5f5;
            box-shadow: 0 0 8px rgba(66, 165, 245, 0.3);
        }

        button:active {
            transform: scale(0.95);
        }

        button:disabled {
            opacity: 0.4;
            cursor: not-allowed;
        }

        .btn-run {
            background: #2e7d32;
            border-color: #43a047;
        }

        .btn-run:hover {
            background: #43a047;
            border-color: #66bb6a;
        }

        .btn-save {
            background: #4527a0;
            border-color: #5e35b1;
        }

        .btn-save:hover {
            background: #5e35b1;
            border-color: #7e57c2;
        }

        .btn-clear {
            background: #c62828;
            border-color: #e53935;
        }

        .btn-clear:hover {
            background: #e53935;
            border-color: #ef5350;
        }

        .status {
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 10px;
            margin-left: auto;
        }

        .status-indicator {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #4caf50;
            animation: pulse 2s infinite;
        }

        .status-indicator.running {
            background: #ff9800;
            animation: pulse 0.5s infinite;
        }

        .status-indicator.error {
            background: #f44336;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: #1a1a1a; }
        ::-webkit-scrollbar-thumb { background: #444; border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: #666; }

        /* ===== MODAL (new file/folder/rename prompt) ===== */
        .modal-overlay {
            position: fixed;
            inset: 0;
            background: rgba(0,0,0,0.6);
            display: none;
            align-items: center;
            justify-content: center;
            z-index: 1000;
        }

        .modal-overlay.show {
            display: flex;
        }

        .modal-box {
            background: #202020;
            border: 1px solid #333;
            border-radius: 6px;
            padding: 16px;
            width: 280px;
        }

        .modal-box h3 {
            font-size: 13px;
            color: #64b5f6;
            margin-bottom: 10px;
        }

        .modal-box input {
            width: 100%;
            background: #141414;
            border: 1px solid #333;
            color: #e0e0e0;
            padding: 7px 8px;
            font-family: monospace;
            font-size: 12px;
            border-radius: 3px;
            outline: none;
            margin-bottom: 12px;
        }

        .modal-box input:focus {
            border-color: #0d47a1;
        }

        .modal-actions {
            display: flex;
            justify-content: flex-end;
            gap: 8px;
        }

        .modal-actions button {
            padding: 6px 14px;
        }

        .btn-cancel {
            background: #333;
            border-color: #444;
        }

        .btn-cancel:hover {
            background: #444;
        }

        /* ===== CONTEXT MENU ===== */
        .context-menu {
            position: fixed;
            background: #202020;
            border: 1px solid #333;
            border-radius: 4px;
            padding: 4px 0;
            font-size: 12px;
            z-index: 1001;
            display: none;
            min-width: 130px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.4);
        }

        .context-menu.show {
            display: block;
        }

        .context-menu-item {
            padding: 7px 12px;
            cursor: pointer;
        }

        .context-menu-item:hover {
            background: #0d47a1;
        }

        @media (max-width: 768px) {
            .sidebar {
                position: absolute;
                top: 45px;
                bottom: 0;
                left: 0;
                z-index: 500;
                box-shadow: 4px 0 12px rgba(0,0,0,0.5);
            }
            .editor-section { height: 60%; }
            .output-section { height: 40%; }
        }
    </style>
</head>
<body>
    <div class="app">
        <div class="header">
            <div class="header-left">
                <button class="icon-btn" id="sidebarToggle" title="Toggle file explorer" style="font-size:16px;">☰</button>
                <h1>☕ JAVA IDE</h1>
                <div class="header-info">Termux | <span id="timestamp"></span></div>
            </div>
            <div class="header-buttons">
                <button class="btn-save" onclick="saveCurrentFile()" title="Save (Ctrl+S)">💾<span class="btn-label"> SAVE</span></button>
                <button class="btn-run" onclick="compileAndRun()" title="Run (Ctrl+Enter)">▶<span class="btn-label"> RUN</span></button>
                <button class="btn-clear" onclick="clearCode()" title="Clear file">🗑️<span class="btn-label"> CLEAR</span></button>
            </div>
        </div>

        <div class="body-row">
            <div class="sidebar" id="sidebar">
                <div class="sidebar-header">
                    <span>Explorer</span>
                    <div class="sidebar-actions">
                        <button class="icon-btn" title="New File" onclick="promptNewFile()">📄+</button>
                        <button class="icon-btn" title="New Folder" onclick="promptNewFolder()">📁+</button>
                        <button class="icon-btn" title="Refresh" onclick="loadTree()">⟳</button>
                    </div>
                </div>
                <div class="tree" id="tree"></div>
            </div>

            <div class="main-content">
                <div class="tabs" id="tabs"></div>

                <div class="editor-section">
                    <div class="section-title">
                        <span id="currentFileLabel">📝 NO FILE OPEN</span>
                    </div>
                    <div class="editor-wrapper">
                        <div id="lineNumbers">1</div>
                        <textarea id="codeEditor" spellcheck="false" placeholder="Open or create a file from the sidebar to start coding...

public class Main {
    public static void main(String[] args) {
        System.out.println(&quot;Hello World&quot;);
    }
}"></textarea>
                    </div>
                </div>

                <div class="output-section">
                    <div class="section-title">📤 OUTPUT</div>
                    <div id="output"></div>
                    <div class="output-controls">
                        <div class="status">
                            <span class="status-indicator" id="statusIndicator"></span>
                            <span id="statusText">Ready</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- New file/folder/rename modal -->
    <div class="modal-overlay" id="modalOverlay">
        <div class="modal-box">
            <h3 id="modalTitle">New File</h3>
            <input type="text" id="modalInput" placeholder="name.java" autocomplete="off" autocapitalize="off" />
            <div class="modal-actions">
                <button class="btn-cancel" onclick="closeModal()">Cancel</button>
                <button class="btn-save" id="modalConfirmBtn" onclick="confirmModal()">Create</button>
            </div>
        </div>
    </div>

    <!-- Right-click context menu -->
    <div class="context-menu" id="contextMenu">
        <div class="context-menu-item" id="ctxNewFile">📄 New File</div>
        <div class="context-menu-item" id="ctxNewFolder">📁 New Folder</div>
        <div class="context-menu-item" id="ctxRename">✏️ Rename</div>
        <div class="context-menu-item" id="ctxDelete">🗑️ Delete</div>
    </div>

    <script>
        // ============================================================
        // STATE
        // ============================================================
        let openTabs = [];       // [{ path, name, content, dirty }]
        let activeTabPath = null;
        let treeData = [];
        let expandedFolders = new Set();
        let contextTarget = null; // { path, type } for right-clicked node
        let modalMode = null;     // 'file' | 'folder' | 'rename'
        let modalTargetDir = '';  // dir to create inside, for file/folder modes
        let modalRenameTarget = null;

        // ============================================================
        // TIME
        // ============================================================
        function updateTime() {
            const now = new Date();
            document.getElementById('timestamp').textContent =
                now.toLocaleString('en-IN', { hour12: true, timeZone: 'Asia/Kolkata' });
        }
        updateTime();
        setInterval(updateTime, 1000);

        // ============================================================
        // OUTPUT LOG
        // ============================================================
        function log(message, type = 'info') {
            const output = document.getElementById('output');
            const line = document.createElement('div');
            line.className = `output-line output-${type}`;
            line.textContent = message;
            output.appendChild(line);
            output.scrollTop = output.scrollHeight;
        }

        function clearOutput() {
            document.getElementById('output').innerHTML = '';
        }

        function setStatus(text, type = 'ready') {
            const indicator = document.getElementById('statusIndicator');
            const statusText = document.getElementById('statusText');
            indicator.className = 'status-indicator';
            if (type === 'running') indicator.classList.add('running');
            if (type === 'error') indicator.classList.add('error');
            statusText.textContent = text;
        }

        // ============================================================
        // FILE TREE
        // ============================================================
        async function loadTree() {
            try {
                const res = await fetch('/api/tree');
                const data = await res.json();
                if (data.success) {
                    treeData = data.tree;
                    renderTree();
                }
            } catch (err) {
                log('❌ Failed to load file tree: ' + err, 'error');
            }
        }

        function renderTree() {
            const container = document.getElementById('tree');
            container.innerHTML = '';
            if (!treeData.length) {
                const empty = document.createElement('div');
                empty.className = 'tree-empty';
                empty.textContent = 'No files yet. Tap 📄+ to create one.';
                container.appendChild(empty);
                return;
            }
            container.appendChild(renderNodes(treeData, 0));
        }

        function renderNodes(nodes, depth) {
            const frag = document.createDocumentFragment();
            for (const node of nodes) {
                frag.appendChild(renderNode(node, depth));
            }
            return frag;
        }

        function renderNode(node, depth) {
            const wrapper = document.createElement('div');
            wrapper.className = 'tree-node';

            const row = document.createElement('div');
            row.className = 'tree-row';
            row.style.paddingLeft = (8 + depth * 14) + 'px';
            row.dataset.path = node.path;
            row.dataset.type = node.type;

            if (activeTabPath === node.path) row.classList.add('active');

            if (node.type === 'folder') {
                const isOpen = expandedFolders.has(node.path);
                const caret = document.createElement('span');
                caret.className = 'caret' + (isOpen ? ' open' : '');
                caret.textContent = '▶';
                row.appendChild(caret);

                const icon = document.createElement('span');
                icon.className = 'icon';
                icon.textContent = isOpen ? '📂' : '📁';
                row.appendChild(icon);

                const label = document.createElement('span');
                label.textContent = node.name;
                row.appendChild(label);

                row.addEventListener('click', () => {
                    if (expandedFolders.has(node.path)) {
                        expandedFolders.delete(node.path);
                    } else {
                        expandedFolders.add(node.path);
                    }
                    renderTree();
                });

                row.addEventListener('contextmenu', (e) => {
                    e.preventDefault();
                    openContextMenu(e, node.path, 'folder');
                });

                wrapper.appendChild(row);

                const childrenWrap = document.createElement('div');
                childrenWrap.className = 'tree-children' + (isOpen ? ' open' : '');
                if (isOpen && node.children) {
                    childrenWrap.appendChild(renderNodes(node.children, depth + 1));
                }
                wrapper.appendChild(childrenWrap);
            } else {
                const spacer = document.createElement('span');
                spacer.className = 'caret';
                spacer.textContent = '';
                row.appendChild(spacer);

                const icon = document.createElement('span');
                icon.className = 'icon';
                icon.textContent = fileIcon(node.name);
                row.appendChild(icon);

                const label = document.createElement('span');
                label.textContent = node.name;
                row.appendChild(label);

                row.addEventListener('click', () => openFile(node.path, node.name));
                row.addEventListener('contextmenu', (e) => {
                    e.preventDefault();
                    openContextMenu(e, node.path, 'file');
                });

                wrapper.appendChild(row);
            }

            return wrapper;
        }

        function fileIcon(name) {
            if (name.endsWith('.java')) return '☕';
            if (name.endsWith('.txt')) return '📃';
            if (name.endsWith('.md')) return '📘';
            if (name.endsWith('.json')) return '🔧';
            return '📄';
        }

        // ============================================================
        // CONTEXT MENU
        // ============================================================
        const contextMenuEl = document.getElementById('contextMenu');

        function openContextMenu(e, path, type) {
            contextTarget = { path, type };
            contextMenuEl.style.left = e.clientX + 'px';
            contextMenuEl.style.top = e.clientY + 'px';
            contextMenuEl.classList.add('show');
        }

        function closeContextMenu() {
            contextMenuEl.classList.remove('show');
            contextTarget = null;
        }

        document.addEventListener('click', (e) => {
            if (!contextMenuEl.contains(e.target)) closeContextMenu();
        });

        document.getElementById('ctxNewFile').addEventListener('click', () => {
            const dir = contextTarget ? (contextTarget.type === 'folder' ? contextTarget.path : parentDir(contextTarget.path)) : '';
            closeContextMenu();
            promptNewFile(dir);
        });

        document.getElementById('ctxNewFolder').addEventListener('click', () => {
            const dir = contextTarget ? (contextTarget.type === 'folder' ? contextTarget.path : parentDir(contextTarget.path)) : '';
            closeContextMenu();
            promptNewFolder(dir);
        });

        document.getElementById('ctxRename').addEventListener('click', () => {
            const target = contextTarget;
            closeContextMenu();
            if (target) promptRename(target.path);
        });

        document.getElementById('ctxDelete').addEventListener('click', () => {
            const target = contextTarget;
            closeContextMenu();
            if (target) deleteNode(target.path, target.type);
        });

        function parentDir(path) {
            const idx = path.lastIndexOf('/');
            return idx === -1 ? '' : path.substring(0, idx);
        }

        // ============================================================
        // MODAL (new file / new folder / rename)
        // ============================================================
        const modalOverlay = document.getElementById('modalOverlay');
        const modalInput = document.getElementById('modalInput');
        const modalTitle = document.getElementById('modalTitle');
        const modalConfirmBtn = document.getElementById('modalConfirmBtn');

        function promptNewFile(dir) {
            modalMode = 'file';
            modalTargetDir = dir || '';
            modalTitle.textContent = 'New File' + (dir ? ' in /' + dir : '');
            modalInput.placeholder = 'name.java';
            modalInput.value = '';
            modalConfirmBtn.textContent = 'Create';
            showModal();
        }

        function promptNewFolder(dir) {
            modalMode = 'folder';
            modalTargetDir = dir || '';
            modalTitle.textContent = 'New Folder' + (dir ? ' in /' + dir : '');
            modalInput.placeholder = 'folder-name';
            modalInput.value = '';
            modalConfirmBtn.textContent = 'Create';
            showModal();
        }

        function promptRename(path) {
            modalMode = 'rename';
            modalRenameTarget = path;
            const currentName = path.split('/').pop();
            modalTitle.textContent = 'Rename';
            modalInput.placeholder = 'new-name';
            modalInput.value = currentName;
            modalConfirmBtn.textContent = 'Rename';
            showModal();
        }

        function showModal() {
            modalOverlay.classList.add('show');
            setTimeout(() => { modalInput.focus(); modalInput.select(); }, 50);
        }

        function closeModal() {
            modalOverlay.classList.remove('show');
            modalMode = null;
            modalRenameTarget = null;
        }

        modalInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') { e.preventDefault(); confirmModal(); }
            if (e.key === 'Escape') { e.preventDefault(); closeModal(); }
        });

        async function confirmModal() {
            const value = modalInput.value.trim();
            if (!value) return;

            if (modalMode === 'file') {
                const fullPath = modalTargetDir ? modalTargetDir + '/' + value : value;
                closeModal();
                await createFile(fullPath);
            } else if (modalMode === 'folder') {
                const fullPath = modalTargetDir ? modalTargetDir + '/' + value : value;
                closeModal();
                await createFolder(fullPath);
            } else if (modalMode === 'rename') {
                const oldPath = modalRenameTarget;
                const dir = parentDir(oldPath);
                const newPath = dir ? dir + '/' + value : value;
                closeModal();
                await renameNode(oldPath, newPath);
            }
        }

        // ============================================================
        // API CALLS: file/folder CRUD
        // ============================================================
        async function createFile(path) {
            try {
                const res = await fetch('/api/file', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ path: path, content: '' })
                });
                const data = await res.json();
                if (data.success) {
                    await loadTree();
                    expandParents(path);
                    renderTree();
                    openFile(path, path.split('/').pop());
                    log('✅ Created ' + path, 'success');
                } else {
                    log('❌ ' + data.error, 'error');
                }
            } catch (err) {
                log('❌ Error creating file: ' + err, 'error');
            }
        }

        async function createFolder(path) {
            try {
                const res = await fetch('/api/folder', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ path: path })
                });
                const data = await res.json();
                if (data.success) {
                    expandedFolders.add(path);
                    await loadTree();
                    log('✅ Created folder ' + path, 'success');
                } else {
                    log('❌ ' + data.error, 'error');
                }
            } catch (err) {
                log('❌ Error creating folder: ' + err, 'error');
            }
        }

        async function deleteNode(path, type) {
            if (!confirm(`Delete ${type} "${path}"? This cannot be undone.`)) return;
            try {
                const res = await fetch('/api/delete', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ path: path })
                });
                const data = await res.json();
                if (data.success) {
                    // close any open tabs under this path
                    openTabs = openTabs.filter(t => !(t.path === path || t.path.startsWith(path + '/')));
                    if (activeTabPath === path || (activeTabPath && activeTabPath.startsWith(path + '/'))) {
                        activeTabPath = openTabs.length ? openTabs[openTabs.length - 1].path : null;
                    }
                    await loadTree();
                    renderTabs();
                    loadActiveTabIntoEditor();
                    log('🗑️ Deleted ' + path, 'info');
                } else {
                    log('❌ ' + data.error, 'error');
                }
            } catch (err) {
                log('❌ Error deleting: ' + err, 'error');
            }
        }

        async function renameNode(oldPath, newPath) {
            try {
                const res = await fetch('/api/rename', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ old_path: oldPath, new_path: newPath })
                });
                const data = await res.json();
                if (data.success) {
                    // update open tabs referencing this path (or nested under it)
                    openTabs.forEach(t => {
                        if (t.path === oldPath) {
                            t.path = newPath;
                            t.name = newPath.split('/').pop();
                        } else if (t.path.startsWith(oldPath + '/')) {
                            t.path = newPath + t.path.substring(oldPath.length);
                        }
                    });
                    if (activeTabPath === oldPath) activeTabPath = newPath;
                    await loadTree();
                    renderTabs();
                    updateFileLabel();
                    log('✏️ Renamed to ' + newPath, 'success');
                } else {
                    log('❌ ' + data.error, 'error');
                }
            } catch (err) {
                log('❌ Error renaming: ' + err, 'error');
            }
        }

        function expandParents(path) {
            const parts = path.split('/');
            let acc = '';
            for (let i = 0; i < parts.length - 1; i++) {
                acc = acc ? acc + '/' + parts[i] : parts[i];
                expandedFolders.add(acc);
            }
        }

        // ============================================================
        // TABS
        // ============================================================
        async function openFile(path, name) {
            const existing = openTabs.find(t => t.path === path);
            if (existing) {
                activeTabPath = path;
                renderTabs();
                loadActiveTabIntoEditor();
                renderTree();
                return;
            }

            try {
                const res = await fetch('/api/file?path=' + encodeURIComponent(path));
                const data = await res.json();
                if (data.success) {
                    openTabs.push({ path, name, content: data.content, dirty: false });
                    activeTabPath = path;
                    renderTabs();
                    loadActiveTabIntoEditor();
                    renderTree();
                } else {
                    log('❌ ' + data.error, 'error');
                }
            } catch (err) {
                log('❌ Error opening file: ' + err, 'error');
            }
        }

        function renderTabs() {
            const tabsEl = document.getElementById('tabs');
            tabsEl.innerHTML = '';

            if (!openTabs.length) {
                const msg = document.createElement('div');
                msg.className = 'no-tabs-msg';
                msg.textContent = 'No files open';
                tabsEl.appendChild(msg);
                return;
            }

            openTabs.forEach(tab => {
                const tabEl = document.createElement('div');
                tabEl.className = 'tab' + (tab.path === activeTabPath ? ' active' : '') + (tab.dirty ? ' dirty' : '');

                const dot = document.createElement('span');
                dot.className = 'dot';
                tabEl.appendChild(dot);

                const icon = document.createElement('span');
                icon.textContent = fileIcon(tab.name);
                tabEl.appendChild(icon);

                const label = document.createElement('span');
                label.textContent = tab.name;
                tabEl.appendChild(label);

                const closeX = document.createElement('span');
                closeX.className = 'close-x';
                closeX.textContent = '✕';
                closeX.addEventListener('click', (e) => {
                    e.stopPropagation();
                    closeTab(tab.path);
                });
                tabEl.appendChild(closeX);

                tabEl.addEventListener('click', () => {
                    saveCurrentEditorIntoTabState();
                    activeTabPath = tab.path;
                    renderTabs();
                    loadActiveTabIntoEditor();
                    renderTree();
                });

                tabsEl.appendChild(tabEl);
            });
        }

        function closeTab(path) {
            const tab = openTabs.find(t => t.path === path);
            if (tab && tab.dirty) {
                if (!confirm(`"${tab.name}" has unsaved changes. Close anyway?`)) return;
            }
            openTabs = openTabs.filter(t => t.path !== path);
            if (activeTabPath === path) {
                activeTabPath = openTabs.length ? openTabs[openTabs.length - 1].path : null;
            }
            renderTabs();
            loadActiveTabIntoEditor();
            renderTree();
        }

        function getActiveTab() {
            return openTabs.find(t => t.path === activeTabPath) || null;
        }

        function saveCurrentEditorIntoTabState() {
            const tab = getActiveTab();
            if (tab) tab.content = editor.value;
        }

        function loadActiveTabIntoEditor() {
            const tab = getActiveTab();
            if (tab) {
                editor.disabled = false;
                editor.value = tab.content;
            } else {
                editor.disabled = true;
                editor.value = '';
            }
            updateLineNumbers();
            updateFileLabel();
        }

        function updateFileLabel() {
            const label = document.getElementById('currentFileLabel');
            const tab = getActiveTab();
            if (tab) {
                label.textContent = '📝 ' + tab.path + (tab.dirty ? ' ●' : '');
            } else {
                label.textContent = '📝 NO FILE OPEN';
            }
        }

        function markDirty() {
            const tab = getActiveTab();
            if (tab && !tab.dirty) {
                tab.dirty = true;
                renderTabs();
                updateFileLabel();
            }
        }

        // ============================================================
        // SAVE
        // ============================================================
        async function saveCurrentFile() {
            const tab = getActiveTab();
            if (!tab) {
                log('⚠️ No file open to save. Create or open one first.', 'warning');
                return;
            }
            tab.content = editor.value;
            try {
                setStatus('Saving...', 'running');
                const res = await fetch('/api/file', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ path: tab.path, content: tab.content })
                });
                const data = await res.json();
                if (data.success) {
                    tab.dirty = false;
                    renderTabs();
                    updateFileLabel();
                    setStatus('Saved', 'ready');
                    log('💾 Saved ' + tab.path, 'success');
                } else {
                    setStatus('Save failed', 'error');
                    log('❌ Save failed: ' + data.error, 'error');
                }
            } catch (err) {
                setStatus('Save failed', 'error');
                log('❌ Save error: ' + err, 'error');
            }
        }

        // Ctrl+S to save
        document.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 's') {
                e.preventDefault();
                saveCurrentFile();
            }
        });

        // ============================================================
        // COMPILE & RUN
        // ============================================================
        function compileAndRun() {
            const code = editor.value;

            if (!code.trim()) {
                alert('Pehle kuch code likho na bhai! 😅');
                return;
            }

            clearOutput();
            setStatus('Compiling...', 'running');
            log('🔨 Compilation started...', 'info');

            fetch('/compile', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ code: code })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    log('✅ Compilation successful!', 'success');
                    log('▶ Running program...', 'info');
                    log('─'.repeat(50), 'info');

                    fetch('/execute', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ class_name: data.class_name, execution_id: data.execution_id })
                    })
                    .then(response => response.json())
                    .then(execData => {
                        if (execData.success) {
                            if (execData.output) {
                                execData.output.split('\\n').forEach(line => {
                                    if (line.trim()) log(line, 'info');
                                });
                            }
                            log('─'.repeat(50), 'info');
                            log('✅ Program executed successfully!', 'success');
                            log(`⏱️ Execution time: ${execData.execution_time}ms`, 'info');
                            setStatus('Success', 'ready');
                        } else {
                            log('❌ Runtime Error:', 'error');
                            log(execData.error, 'error');
                            setStatus('Error', 'error');
                        }
                    })
                    .catch(err => {
                        log('❌ Execution failed: ' + err, 'error');
                        setStatus('Error', 'error');
                    });
                } else {
                    log('❌ Compilation Error:', 'error');
                    log(data.error, 'error');
                    setStatus('Compilation Error', 'error');
                }
            })
            .catch(err => {
                log('❌ Error: ' + err, 'error');
                setStatus('Error', 'error');
            });
        }

        function clearCode() {
            const tab = getActiveTab();
            if (!tab) return;
            if (confirm('Sab code delete kar dunga is file se, sure ho?')) {
                editor.value = '';
                tab.content = '';
                markDirty();
                clearOutput();
                setStatus('Cleared', 'ready');
                updateLineNumbers();
            }
        }

        // ============================================================
        // SIDEBAR TOGGLE
        // ============================================================
        document.getElementById('sidebarToggle').addEventListener('click', () => {
            document.getElementById('sidebar').classList.toggle('collapsed');
        });

        // ============================================================
        // ADVANCED EDITOR (bracket auto-close, indent, line numbers)
        // ============================================================
        const editor = document.getElementById('codeEditor');
        const lineNumbers = document.getElementById('lineNumbers');

        const bracketPairs = { '(': ')', '[': ']', '{': '}', "'": "'", '"': '"' };
        const openBrackets = Object.keys(bracketPairs);
        const closeBrackets = Object.values(bracketPairs);

        function updateLineNumbers() {
            const lines = editor.value.split('\\n').length;
            let out = '';
            for (let i = 1; i <= lines; i++) out += i + '\\n';
            lineNumbers.textContent = out;
        }

        function syncScroll() {
            lineNumbers.scrollTop = editor.scrollTop;
        }

        function getIndent(line) {
            const m = line.match(/^[ \\t]*/);
            return m ? m[0] : '';
        }

        // Bracket auto-close via beforeinput (reliable on Android/Gboard IMEs,
        // unlike keydown's e.key which often reports "Unidentified" there)
        editor.addEventListener('beforeinput', (e) => {
            if (e.inputType !== 'insertText' || !e.data) return;

            const key = e.data;
            const start = editor.selectionStart;
            const end = editor.selectionEnd;
            const text = editor.value;

            if (closeBrackets.includes(key) && start === end && text[start] === key) {
                e.preventDefault();
                editor.selectionStart = editor.selectionEnd = start + 1;
                return;
            }

            if (openBrackets.includes(key)) {
                e.preventDefault();
                const closing = bracketPairs[key];

                if (start !== end) {
                    const selected = text.substring(start, end);
                    editor.value = text.substring(0, start) + key + selected + closing + text.substring(end);
                    editor.selectionStart = start + 1;
                    editor.selectionEnd = start + 1 + selected.length;
                } else {
                    if ((key === "'" || key === '"') && text[start] === key) {
                        editor.selectionStart = editor.selectionEnd = start + 1;
                    } else {
                        editor.value = text.substring(0, start) + key + closing + text.substring(start);
                        editor.selectionStart = editor.selectionEnd = start + 1;
                    }
                }
                markDirty();
                updateLineNumbers();
            }
        });

        editor.addEventListener('keydown', (e) => {
            const start = editor.selectionStart;
            const end = editor.selectionEnd;
            const text = editor.value;
            const key = e.key;

            if ((e.ctrlKey || e.metaKey) && key === 'Enter') {
                e.preventDefault();
                compileAndRun();
                return;
            }

            if (key === 'Backspace' && start === end && start > 0) {
                const leftChar = text[start - 1];
                const rightChar = text[start];
                if (bracketPairs[leftChar] === rightChar) {
                    e.preventDefault();
                    editor.value = text.substring(0, start - 1) + text.substring(start + 1);
                    editor.selectionStart = editor.selectionEnd = start - 1;
                    markDirty();
                    updateLineNumbers();
                    return;
                }
            }

            if (key === 'Tab') {
                e.preventDefault();
                if (start === end) {
                    editor.value = text.substring(0, start) + '    ' + text.substring(start);
                    editor.selectionStart = editor.selectionEnd = start + 4;
                } else {
                    const before = text.substring(0, start);
                    const selected = text.substring(start, end);
                    const after = text.substring(end);
                    const lines = selected.split('\\n');

                    if (e.shiftKey) {
                        let removedFirst = 0;
                        const newLines = lines.map((l, i) => {
                            if (l.startsWith('    ')) {
                                if (i === 0) removedFirst = 4;
                                return l.slice(4);
                            } else if (l.startsWith('\\t')) {
                                if (i === 0) removedFirst = 1;
                                return l.slice(1);
                            }
                            return l;
                        });
                        const newSelected = newLines.join('\\n');
                        editor.value = before + newSelected + after;
                        editor.selectionStart = Math.max(start - removedFirst, before.lastIndexOf('\\n') + 1);
                        editor.selectionEnd = start - removedFirst + newSelected.length;
                    } else {
                        const newSelected = lines.map(l => '    ' + l).join('\\n');
                        editor.value = before + newSelected + after;
                        editor.selectionStart = start + 4;
                        editor.selectionEnd = start + newSelected.length;
                    }
                }
                markDirty();
                updateLineNumbers();
                return;
            }

            if (key === 'Enter') {
                e.preventDefault();

                const before = text.substring(0, start);
                const after = text.substring(end);

                const lines = before.split('\\n');
                const currentLine = lines[lines.length - 1];
                const currentIndent = getIndent(currentLine);

                const trimmedLine = currentLine.trim();
                const lastChar = trimmedLine.slice(-1);
                const nextChar = after.trimStart().charAt(0);

                const opensBlock = lastChar === '{' || lastChar === '(' || lastChar === '[';
                const closesBlock = closeBrackets.includes(nextChar) &&
                    ((lastChar === '{' && nextChar === '}') ||
                     (lastChar === '(' && nextChar === ')') ||
                     (lastChar === '[' && nextChar === ']'));

                if (opensBlock && closesBlock) {
                    const innerIndent = currentIndent + '    ';
                    const insertion = '\\n' + innerIndent + '\\n' + currentIndent;
                    editor.value = before + insertion + after;
                    editor.selectionStart = editor.selectionEnd = start + 1 + innerIndent.length;
                } else if (opensBlock) {
                    const innerIndent = currentIndent + '    ';
                    const insertion = '\\n' + innerIndent;
                    editor.value = before + insertion + after;
                    editor.selectionStart = editor.selectionEnd = start + insertion.length;
                } else {
                    const insertion = '\\n' + currentIndent;
                    editor.value = before + insertion + after;
                    editor.selectionStart = editor.selectionEnd = start + insertion.length;
                }
                markDirty();
                updateLineNumbers();
                return;
            }
        });

        editor.addEventListener('input', () => {
            markDirty();
            updateLineNumbers();
        });
        editor.addEventListener('scroll', syncScroll);

        // ============================================================
        // WARN ON UNLOAD IF UNSAVED CHANGES
        // ============================================================
        window.addEventListener('beforeunload', (e) => {
            saveCurrentEditorIntoTabState();
            if (openTabs.some(t => t.dirty)) {
                e.preventDefault();
                e.returnValue = '';
            }
        });

        // ============================================================
        // INIT
        // ============================================================
        editor.disabled = true;
        loadTree();
        renderTabs();
        updateLineNumbers();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

# ============ FILE / PROJECT MANAGEMENT API ============
PROJECTS_DIR = os.path.expanduser('~/java_ide/projects')
os.makedirs(PROJECTS_DIR, exist_ok=True)


def safe_path(rel_path):
    """Resolve a relative path against PROJECTS_DIR and block path traversal."""
    rel_path = (rel_path or '').lstrip('/')
    abs_path = os.path.normpath(os.path.join(PROJECTS_DIR, rel_path))
    if not (abs_path == PROJECTS_DIR.rstrip('/') or abs_path.startswith(PROJECTS_DIR.rstrip('/') + os.sep)):
        raise ValueError('Invalid path')
    return abs_path


def build_tree(dir_path, rel=''):
    """Recursively build a JSON-friendly tree of the projects directory."""
    entries = []
    try:
        items = sorted(os.listdir(dir_path), key=lambda n: (not os.path.isdir(os.path.join(dir_path, n)), n.lower()))
    except FileNotFoundError:
        return entries

    for name in items:
        if name.startswith('.'):
            continue
        full = os.path.join(dir_path, name)
        item_rel = (rel + '/' + name) if rel else name
        if os.path.isdir(full):
            entries.append({
                'name': name,
                'path': item_rel,
                'type': 'folder',
                'children': build_tree(full, item_rel)
            })
        else:
            entries.append({
                'name': name,
                'path': item_rel,
                'type': 'file'
            })
    return entries


@app.route('/api/tree', methods=['GET'])
def api_tree():
    try:
        return jsonify({'success': True, 'tree': build_tree(PROJECTS_DIR)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/file', methods=['GET'])
def api_read_file():
    try:
        rel_path = request.args.get('path', '')
        abs_path = safe_path(rel_path)
        if not os.path.isfile(abs_path):
            return jsonify({'success': False, 'error': 'File not found'})
        with open(abs_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        return jsonify({'success': True, 'content': content, 'path': rel_path})
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid path'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/file', methods=['POST'])
def api_save_file():
    """Create or overwrite a file. Body: { path, content, create_dirs? }"""
    try:
        data = request.json
        rel_path = data.get('path', '')
        content = data.get('content', '')
        if not rel_path.strip():
            return jsonify({'success': False, 'error': 'File name required'})

        abs_path = safe_path(rel_path)
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)

        if os.path.isdir(abs_path):
            return jsonify({'success': False, 'error': 'A folder with this name already exists'})

        with open(abs_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return jsonify({'success': True, 'path': rel_path})
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid path'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/folder', methods=['POST'])
def api_create_folder():
    """Create a new folder. Body: { path }"""
    try:
        data = request.json
        rel_path = data.get('path', '')
        if not rel_path.strip():
            return jsonify({'success': False, 'error': 'Folder name required'})

        abs_path = safe_path(rel_path)
        if os.path.exists(abs_path):
            return jsonify({'success': False, 'error': 'Already exists'})

        os.makedirs(abs_path, exist_ok=True)
        return jsonify({'success': True, 'path': rel_path})
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid path'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/delete', methods=['POST'])
def api_delete():
    """Delete a file or folder. Body: { path }"""
    try:
        data = request.json
        rel_path = data.get('path', '')
        abs_path = safe_path(rel_path)

        if not os.path.exists(abs_path):
            return jsonify({'success': False, 'error': 'Not found'})

        if os.path.isdir(abs_path):
            shutil.rmtree(abs_path)
        else:
            os.remove(abs_path)

        return jsonify({'success': True})
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid path'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/rename', methods=['POST'])
def api_rename():
    """Rename/move a file or folder. Body: { old_path, new_path }"""
    try:
        data = request.json
        old_rel = data.get('old_path', '')
        new_rel = data.get('new_path', '')
        old_abs = safe_path(old_rel)
        new_abs = safe_path(new_rel)

        if not os.path.exists(old_abs):
            return jsonify({'success': False, 'error': 'Source not found'})
        if os.path.exists(new_abs):
            return jsonify({'success': False, 'error': 'Destination already exists'})

        os.makedirs(os.path.dirname(new_abs), exist_ok=True)
        shutil.move(old_abs, new_abs)
        return jsonify({'success': True, 'path': new_rel})
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid path'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/compile', methods=['POST'])
def compile_code():
    """Compile Java code"""
    try:
        data = request.json
        code = data.get('code', '')
        
        if not code.strip():
            return jsonify({
                'success': False,
                'error': 'Code is empty!'
            })
        
        # Extract class name from code
        import re
        match = re.search(r'public\s+class\s+(\w+)', code)
        if not match:
            return jsonify({
                'success': False,
                'error': 'No public class found! Likho: public class YourClassName { ... }'
            })
        
        class_name = match.group(1)
        
        # Create temp directory for this compilation
        exec_id = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        exec_dir = os.path.join(WORK_DIR, exec_id)
        os.makedirs(exec_dir, exist_ok=True)
        
        # Write Java file
        java_file = os.path.join(exec_dir, f'{class_name}.java')
        with open(java_file, 'w') as f:
            f.write(code)
        
        # Compile
        result = subprocess.run(
            ['javac', java_file],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=exec_dir
        )
        
        if result.returncode != 0:
            return jsonify({
                'success': False,
                'error': result.stderr or 'Compilation error occurred'
            })
        
        return jsonify({
            'success': True,
            'class_name': class_name,
            'execution_id': exec_id,
            'message': 'Compilation successful!'
        })
    
    except subprocess.TimeoutExpired:
        return jsonify({
            'success': False,
            'error': 'Compilation timeout - code lag gaya!'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error: {str(e)}'
        })

@app.route('/execute', methods=['POST'])
def execute_code():
    """Execute compiled Java code"""
    try:
        data = request.json
        class_name = data.get('class_name', '')
        exec_id = data.get('execution_id', '')
        
        exec_dir = os.path.join(WORK_DIR, exec_id)
        
        if not os.path.exists(exec_dir):
            return jsonify({
                'success': False,
                'error': 'Execution directory not found!'
            })
        
        # Execute Java program
        start_time = datetime.now()
        result = subprocess.run(
            ['java', class_name],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=exec_dir
        )
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        if result.returncode != 0:
            error_msg = result.stderr if result.stderr else 'Unknown runtime error'
            return jsonify({
                'success': False,
                'error': error_msg,
                'execution_time': execution_time
            })
        
        # Cleanup temp files
        try:
            shutil.rmtree(exec_dir)
        except:
            pass
        
        return jsonify({
            'success': True,
            'output': result.stdout,
            'execution_time': execution_time
        })
    
    except subprocess.TimeoutExpired:
        return jsonify({
            'success': False,
            'error': 'Program timeout - infinite loop ya bahut bada program!'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error: {str(e)}'
        })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
