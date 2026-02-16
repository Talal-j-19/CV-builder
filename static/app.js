const API_URL = "";
let TOKEN = localStorage.getItem("token");

// --- Initialization ---
document.addEventListener("DOMContentLoaded", () => {
    if (TOKEN) {
        showApp();
    }
});

// --- Auth ---
function showAuth(type) {
    document.getElementById("login-form").style.display = type === 'login' ? 'block' : 'none';
    document.getElementById("register-form").style.display = type === 'register' ? 'block' : 'none';

    // Toggle active tab style manually if needed
}

async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById("login-email").value;
    const password = document.getElementById("login-password").value;

    try {
        const formData = new FormData();
        formData.append("username", email);
        formData.append("password", password);

        const res = await fetch(`${API_URL}/auth/login`, {
            method: "POST",
            body: formData
        });

        if (!res.ok) throw await res.text();

        const data = await res.json();
        TOKEN = data.access_token;
        localStorage.setItem("token", TOKEN);
        showApp();
    } catch (err) {
        alert("Login failed: " + err);
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const name = document.getElementById("reg-name").value;
    const email = document.getElementById("reg-email").value;
    const password = document.getElementById("reg-password").value;

    try {
        const res = await fetch(`${API_URL}/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password, full_name: name })
        });

        if (!res.ok) throw await res.text();

        alert("Registration success! Please login.");
        showAuth('login');
    } catch (err) {
        alert("Registration failed: " + err);
    }
}

function showApp() {
    document.getElementById("auth-container").style.display = "none";
    document.getElementById("app-container").style.display = "flex";
    // Usually fetch user info here
}

function logout() {
    localStorage.removeItem("token");
    location.reload();
}

document.getElementById("login-form").addEventListener("submit", handleLogin);
document.getElementById("register-form").addEventListener("submit", handleRegister);

// --- Navigation ---
function showTab(tabId) {
    document.querySelectorAll(".tab-content").forEach(el => el.classList.remove("active"));
    document.querySelectorAll(".nav-btn").forEach(el => el.classList.remove("active"));

    document.getElementById(`tab-${tabId}`).classList.add("active");
    // Find button (simplified)
}

// --- Features ---

// 1. Simple Generate
async function generateSimple() {
    const desc = document.getElementById("simple-desc").value;
    if (!desc) return alert("Please enter a description");

    const btn = event.target;
    btn.innerText = "Generating...";
    btn.disabled = true;

    try {
        const res = await fetch(`${API_URL}/generate`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${TOKEN}`
            },
            body: JSON.stringify({ description: desc })
        });

        if (!res.ok) throw await res.text();
        const data = await res.json();
        showPreview(data);
    } catch (err) {
        alert("Generation Error: " + err);
    } finally {
        btn.innerText = "Generate CV";
        btn.disabled = false;
    }
}

// 2. Structured Generate
async function generateStructured() {
    // Collect Data
    const data = {
        template_name: "Basic",
        data: {
            basics: {
                name: document.getElementById("bf-name").value,
                email: document.getElementById("bf-email").value,
                phone: document.getElementById("bf-phone").value,
                summary: document.getElementById("bf-summary").value,
            },
            work: collectWork(),
            education: collectEdu()
        }
    };

    try {
        const res = await fetch(`${API_URL}/generate/structured`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${TOKEN}`
            },
            body: JSON.stringify(data)
        });

        if (!res.ok) throw await res.text();
        const resData = await res.json();
        showPreview(resData);
    } catch (err) {
        alert("Generation Error: " + err);
    }
}

// 3. Parse
async function uploadAndParse() {
    const fileInput = document.getElementById("parse-file");
    if (!fileInput.files[0]) return alert("Select a file first");

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    document.getElementById("parse-status").innerText = "Parsing... please wait (10-20s)";

    try {
        const res = await fetch(`${API_URL}/parse`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${TOKEN}` },
            body: formData
        });

        if (!res.ok) throw await res.text();
        const result = await res.json();

        let parsed = result.data;
        // Clean markdown fencing if present
        parsed = parsed.replace(/```json/g, "").replace(/```/g, "").trim();
        const json = JSON.parse(parsed);

        populateForm(json);
        document.getElementById("parse-status").innerText = "Success! Loaded into Structured Editor.";
        showTab('structured');

    } catch (err) {
        document.getElementById("parse-status").innerText = "Error: " + err;
    }
}

// --- Helpers ---

function showPreview(data) {
    document.getElementById("preview-area").style.display = "flex";

    // Update PDF
    document.getElementById("pdf-viewer").src = data.pdf_url;
    document.getElementById("download-link").href = data.pdf_url;

    // Update Code
    document.getElementById("latex-editor").value = data.latex_code || "";

    // Logs
    document.getElementById("logs-viewer").innerText = data.logs || "No logs";

    setStatus("Generated successfully.");
}

function showPreviewTab(type) {
    document.querySelectorAll('.p-tab').forEach(e => e.classList.remove('active'));
    document.querySelectorAll('.p-content').forEach(e => e.classList.remove('active'));

    document.getElementById(`btn-${type}`).classList.add('active');
    document.getElementById(`view-${type}`).classList.add('active');
}

function setStatus(msg) {
    document.getElementById("status-bar").innerText = msg;
}

// 4. AI Modification
async function modifyCV() {
    const instruction = document.getElementById("ai-instruction").value;
    const currentCode = document.getElementById("latex-editor").value;

    if (!instruction) return alert("Enter an instruction");
    if (!currentCode) return alert("No CV generated yet");

    setStatus("AI Modifying... please wait.");

    try {
        const res = await fetch(`${API_URL}/modify`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${TOKEN}`
            },
            body: JSON.stringify({ latex_code: currentCode, instruction: instruction })
        });

        if (!res.ok) throw await res.text();
        const data = await res.json();
        showPreview(data);
        setStatus("Updated by AI.");
    } catch (err) {
        setStatus("Error: " + err);
        alert(err);
    }
}

// 5. Manual Compile
async function compileManual() {
    const currentCode = document.getElementById("latex-editor").value;
    if (!currentCode) return alert("No Code");

    setStatus("Compiling...");

    try {
        const res = await fetch(`${API_URL}/compile`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${TOKEN}`
            },
            body: JSON.stringify({ latex_code: currentCode })
        });

        if (!res.ok) throw await res.text();
        const data = await res.json();

        // Only update PDF, keep code as is (it's what user typed)
        document.getElementById("pdf-viewer").src = data.pdf_url;
        document.getElementById("download-link").href = data.pdf_url;
        document.getElementById("logs-viewer").innerText = data.logs || "";

        setStatus("Recompiled successfully.");
        showPreviewTab('pdf');
    } catch (err) {
        setStatus("Compilation Error: " + err);
    }
}

// DOM Builders for Dynamic Lists
function addWorkItem(idx, item = {}) {
    const div = document.createElement("div");
    div.className = "item-group";
    div.innerHTML = `
        <input type="text" class="w-company" placeholder="Company" value="${item.company || ''}">
        <input type="text" class="w-pos" placeholder="Position" value="${item.position || ''}">
        <input type="text" class="w-start" placeholder="Start Date" value="${item.startDate || ''}">
        <input type="text" class="w-end" placeholder="End Date" value="${item.endDate || ''}">
        <textarea class="w-sum" placeholder="Summary">${item.summary || ''}</textarea>
        <hr>
    `;
    document.getElementById("work-list").appendChild(div);
}

function addEduItem(idx, item = {}) {
    const div = document.createElement("div");
    div.className = "item-group";
    div.innerHTML = `
        <input type="text" class="e-inst" placeholder="Institution" value="${item.institution || ''}">
        <input type="text" class="e-area" placeholder="Area/Degree" value="${item.area || ''}">
        <input type="text" class="e-start" placeholder="Start Date" value="${item.startDate || ''}">
        <input type="text" class="e-end" placeholder="End Date" value="${item.endDate || ''}">
        <hr>
    `;
    document.getElementById("edu-list").appendChild(div);
}

function collectWork() {
    return Array.from(document.querySelectorAll("#work-list .item-group")).map(el => ({
        company: el.querySelector(".w-company").value,
        position: el.querySelector(".w-pos").value,
        startDate: el.querySelector(".w-start").value,
        endDate: el.querySelector(".w-end").value,
        summary: el.querySelector(".w-sum").value
    }));
}

function collectEdu() {
    return Array.from(document.querySelectorAll("#edu-list .item-group")).map(el => ({
        institution: el.querySelector(".e-inst").value,
        area: el.querySelector(".e-area").value,
        startDate: el.querySelector(".e-start").value,
        endDate: el.querySelector(".e-end").value
    }));
}

function populateForm(json) {
    // Basics
    if (json.basics) {
        document.getElementById("bf-name").value = json.basics.name || "";
        document.getElementById("bf-email").value = json.basics.email || "";
        document.getElementById("bf-phone").value = json.basics.phone || "";
        document.getElementById("bf-summary").value = json.basics.summary || "";
    }

    // Work
    const wContainer = document.getElementById("work-list");
    wContainer.innerHTML = "";
    if (json.work) json.work.forEach(w => addWorkItem(0, w));

    // Edu
    const eContainer = document.getElementById("edu-list");
    eContainer.innerHTML = "";
    if (json.education) json.education.forEach(e => addEduItem(0, e));
}
