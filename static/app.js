const API_URL = window.location.origin + "/api";

// DOM Elements
const loginForm = document.getElementById("loginForm");
const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const fileList = document.getElementById("fileList");
const logoutBtn = document.getElementById("logoutBtn");

// Helper: Get stored user
function getUser() {
    const userStr = localStorage.getItem("telegram_storage_user");
    return userStr ? JSON.parse(userStr) : null;
}

// 1. Login Logic
if (loginForm) {
    // If already logged in, redirect to dashboard
    if (getUser()) {
        window.location.href = "/dashboard";
    }

    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const name = document.getElementById("name").value;
        const botToken = document.getElementById("botToken").value;
        const chatId = document.getElementById("chatId").value;

        const btn = loginForm.querySelector("button");
        const originalText = btn.innerText;
        btn.innerText = "Verifying...";
        btn.disabled = true;

        const formData = new FormData();
        formData.append("name", name);
        formData.append("bot_token", botToken);
        formData.append("chat_id", chatId);

        try {
            const res = await fetch(`${API_URL}/login`, {
                method: "POST",
                body: formData
            });

            if (res.ok) {
                const data = await res.json();
                localStorage.setItem("telegram_storage_user", JSON.stringify(data.user));
                window.location.href = "/dashboard";
            } else {
                const error = await res.json();
                alert("Login Failed: " + error.detail);
                btn.innerText = originalText;
                btn.disabled = false;
            }
        } catch (err) {
            alert("Network Error: " + err.message);
            btn.innerText = originalText;
            btn.disabled = false;
        }
    });
}

// 2. Dashboard Logic
if (fileList) {
    const user = getUser();
    if (!user) {
        window.location.href = "/";
    }

    // Logout
    logoutBtn.addEventListener("click", () => {
        localStorage.removeItem("telegram_storage_user");
        window.location.href = "/";
    });

    // Display User Info
    const userNameEl = document.getElementById("userName");

    if (userNameEl && user) {
        // Fallback for name to ensure something is displayed
        userNameEl.textContent = user.name && user.name.trim() !== "" ? user.name : "User";
    } else if (userNameEl) {
        // If user object is missing for some reason (should be handled by redirect, but just in case)
        userNameEl.textContent = "Guest";
    }

    // Load Files
    async function loadFiles() {
        fileList.innerHTML = '<p style="text-align:center; color: var(--text-secondary);">Loading files...</p>';
        try {
            const res = await fetch(`${API_URL}/files/${user.id}`);
            if (res.ok) {
                const data = await res.json();
                renderFiles(data.files);
            } else {
                fileList.innerHTML = '<p style="text-align:center; color: var(--error-color);">Failed to load files.</p>';
            }
        } catch (err) {
            fileList.innerHTML = '<p style="text-align:center; color: var(--error-color);">Network error.</p>';
        }
    }

    function renderFiles(files) {
        if (files.length === 0) {
            fileList.innerHTML = '<p style="text-align:center; color: var(--text-secondary);">No files uploaded yet.</p>';
            return;
        }
        fileList.innerHTML = "";
        files.forEach(file => {
            const div = document.createElement("div");
            div.className = "file-item";
            div.innerHTML = `
                <div>
                    <strong>${file.metadata.filename}</strong><br>
                    <small style="color:var(--text-secondary)">${(file.metadata.size / 1024).toFixed(2)} KB • ${file.metadata.original_file_count} files</small>
                </div>
                <div style="color:var(--primary-color);">Download ⬇️</div>
            `;
            div.onclick = () => restoreFile(file.telegram_file_id);
            fileList.appendChild(div);
        });
    }

    async function restoreFile(fileId) {
        const originalText = document.body.style.cursor;
        document.body.style.cursor = "wait";
        try {
            const res = await fetch(`${API_URL}/restore/${user.id}/${fileId}`);
            if (res.ok) {
                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = "restored_folder.zip";
                document.body.appendChild(a);
                a.click();
                a.remove();
            } else {
                alert("Restore failed.");
            }
        } catch (err) {
            alert("Error: " + err.message);
        } finally {
            document.body.style.cursor = originalText;
        }
    }

    // Upload Handling
    dropZone.addEventListener("click", () => fileInput.click());

    // Drag & Drop visual feedback
    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.style.borderColor = "var(--primary-color)";
    });
    dropZone.addEventListener("dragleave", () => {
        dropZone.style.borderColor = "rgba(255, 255, 255, 0.2)";
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.style.borderColor = "rgba(255, 255, 255, 0.2)";
        if (e.dataTransfer.files.length > 0) {
            handleUpload(e.dataTransfer.files);
        }
    });

    fileInput.addEventListener("change", () => {
        if (fileInput.files.length > 0) {
            handleUpload(fileInput.files);
        }
    });

    async function handleUpload(files) {
        const formData = new FormData();
        // Assume first file's parent folder name is the folder name, 
        // or just use a generic name if picking individual files.
        // With webkitdirectory, paths are relative.

        let folderName = "Uploaded Folder";
        if (files[0].webkitRelativePath) {
            folderName = files[0].webkitRelativePath.split("/")[0];
        } else {
            folderName = "Uploaded Files Batch";
        }

        formData.append("folder_name", folderName);
        formData.append("user_id", user.id);

        for (let i = 0; i < files.length; i++) {
            // Use webkitRelativePath if available to preserve folder structure
            const fileName = files[i].webkitRelativePath || files[i].name;
            formData.append("files", files[i], fileName);
        }

        // Show loading state
        const originalText = dropZone.innerHTML;
        dropZone.innerHTML = `<h3>⏳ Uploading...</h3><p>Processing ${files.length} files</p>`;
        dropZone.style.pointerEvents = "none";

        try {
            const res = await fetch(`${API_URL}/upload`, {
                method: "POST",
                body: formData
            });

            if (res.ok) {
                dropZone.innerHTML = `<h3>✅ Success!</h3><p>Folder saved to Telegram</p>`;
                loadFiles(); // Refresh list
                setTimeout(() => {
                    dropZone.innerHTML = originalText;
                    dropZone.style.pointerEvents = "auto";
                }, 2000);
            } else {
                const err = await res.json();
                dropZone.innerHTML = `<h3>❌ Error</h3><p>${err.detail}</p>`;
                setTimeout(() => {
                    dropZone.innerHTML = originalText;
                    dropZone.style.pointerEvents = "auto";
                }, 3000);
            }
        } catch (err) {
            dropZone.innerHTML = `<h3>❌ Error</h3><p>${err.message}</p>`;
            setTimeout(() => {
                dropZone.innerHTML = originalText;
                dropZone.style.pointerEvents = "auto";
            }, 3000);
        }
    }

    // Initial Load
    loadFiles();
}
