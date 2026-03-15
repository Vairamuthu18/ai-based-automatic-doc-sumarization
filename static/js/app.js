/* ═══════════════════════════════════════════════════════════════════════
   AI Document Summarizer — Frontend Logic
   ═══════════════════════════════════════════════════════════════════════ */

document.addEventListener("DOMContentLoaded", () => {

    // ── DOM References ───────────────────────────────────────────────
    const tabText      = document.getElementById("tab-text");
    const tabFile      = document.getElementById("tab-file");
    const panelText    = document.getElementById("panel-text");
    const panelFile    = document.getElementById("panel-file");
    const docTextarea  = document.getElementById("doc-text");
    const dropzone     = document.getElementById("dropzone");
    const fileInput    = document.getElementById("file-input");
    const fileInfo     = document.getElementById("file-info");
    const fileName     = document.getElementById("file-name");
    const fileRemove   = document.getElementById("file-remove");
    const lengthToggle = document.getElementById("length-toggle");
    const btnSummarize = document.getElementById("btn-summarize");
    const btnText      = btnSummarize.querySelector(".btn-text");
    const btnLoader    = btnSummarize.querySelector(".btn-loader");
    const errorBar     = document.getElementById("error-bar");
    const errorMsg     = document.getElementById("error-msg");
    const errorDismiss = document.getElementById("error-dismiss");
    const resultsSection = document.getElementById("results-section");
    const resultsBody  = document.getElementById("results-body");
    const btnCopy      = document.getElementById("btn-copy");

    let selectedFile   = null;
    let activeTab      = "text";
    let summaryLength  = "detailed";

    // ── Tab Switching ────────────────────────────────────────────────
    function switchTab(tab) {
        activeTab = tab;
        tabText.classList.toggle("active", tab === "text");
        tabFile.classList.toggle("active", tab === "file");
        panelText.classList.toggle("active", tab === "text");
        panelFile.classList.toggle("active", tab === "file");
    }

    tabText.addEventListener("click", () => switchTab("text"));
    tabFile.addEventListener("click", () => switchTab("file"));

    // ── Summary Length Toggle ────────────────────────────────────────
    lengthToggle.addEventListener("click", (e) => {
        const btn = e.target.closest(".toggle-btn");
        if (!btn) return;
        lengthToggle.querySelectorAll(".toggle-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        summaryLength = btn.dataset.value;
    });

    // ── File Upload — Drag & Drop ────────────────────────────────────
    dropzone.addEventListener("click", () => fileInput.click());

    dropzone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropzone.classList.add("drag-over");
    });

    dropzone.addEventListener("dragleave", () => {
        dropzone.classList.remove("drag-over");
    });

    dropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropzone.classList.remove("drag-over");
        const files = e.dataTransfer.files;
        if (files.length > 0) handleFileSelect(files[0]);
    });

    fileInput.addEventListener("change", () => {
        if (fileInput.files.length > 0) handleFileSelect(fileInput.files[0]);
    });

    function handleFileSelect(file) {
        if (!file.name.toLowerCase().endsWith(".pdf")) {
            showError("Please upload a PDF file.");
            return;
        }
        if (file.size > 20 * 1024 * 1024) {
            showError("File is too large. Maximum size is 20MB.");
            return;
        }
        selectedFile = file;
        fileName.textContent = `📎 ${file.name} (${formatFileSize(file.size)})`;
        fileInfo.style.display = "flex";
        dropzone.style.display = "none";
    }

    fileRemove.addEventListener("click", () => {
        selectedFile = null;
        fileInput.value = "";
        fileInfo.style.display = "none";
        dropzone.style.display = "block";
    });

    function formatFileSize(bytes) {
        if (bytes < 1024) return bytes + " B";
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
        return (bytes / (1024 * 1024)).toFixed(1) + " MB";
    }

    // ── Error Handling ───────────────────────────────────────────────
    function showError(msg) {
        errorMsg.textContent = msg;
        errorBar.style.display = "flex";
        resultsSection.style.display = "none";
    }

    function hideError() {
        errorBar.style.display = "none";
    }

    errorDismiss.addEventListener("click", hideError);

    // ── Submit / Summarize ───────────────────────────────────────────
    btnSummarize.addEventListener("click", async () => {
        hideError();

        // Validate input
        const hasText = activeTab === "text" && docTextarea.value.trim().length > 0;
        const hasFile = activeTab === "file" && selectedFile !== null;

        if (!hasText && !hasFile) {
            showError("Please paste text or upload a PDF file before summarizing.");
            return;
        }

        // Build form data
        const formData = new FormData();

        if (hasFile) {
            formData.append("file", selectedFile);
        } else {
            formData.append("text", docTextarea.value.trim());
        }

        formData.append("doc_type", document.getElementById("doc-type").value);
        formData.append("summary_length", summaryLength);

        const title = document.getElementById("doc-title").value.trim();
        const author = document.getElementById("doc-author").value.trim();
        const date = document.getElementById("doc-date").value.trim();
        if (title)  formData.append("title", title);
        if (author) formData.append("author", author);
        if (date)   formData.append("date", date);

        formData.append("extract_case_law", document.getElementById("opt-case-law").checked);
        formData.append("extract_research", document.getElementById("opt-research").checked);
        formData.append("bullet_abstract", document.getElementById("opt-bullet").checked);

        // Loading state
        setLoading(true);

        try {
            const response = await fetch("/api/summarize", {
                method: "POST",
                body: formData,
            });

            if (!response.ok) {
                const err = await response.json().catch(() => ({ detail: "Unknown server error." }));
                throw new Error(err.detail || "Summarization failed.");
            }

            const data = await response.json();
            renderResults(data);

        } catch (err) {
            showError(err.message || "An unexpected error occurred.");
        } finally {
            setLoading(false);
        }
    });

    function setLoading(loading) {
        btnSummarize.disabled = loading;
        btnText.style.display = loading ? "none" : "inline";
        btnLoader.style.display = loading ? "inline-block" : "none";
    }

    // ── Render Results ───────────────────────────────────────────────
    function renderResults(data) {
        resultsBody.innerHTML = "";
        resultsSection.style.display = "block";

        // Scroll into view
        resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });

        const sections = [];

        // 1. Title
        if (data.title) {
            sections.push(block("📌 Title", `<p>${esc(data.title)}</p>`));
        }

        // 2. Core Topic
        if (data.core_topic) {
            sections.push(block("🎯 Core Topic", `<p>${esc(data.core_topic)}</p>`));
        }

        // 3. Key Points
        if (data.key_points && data.key_points.length) {
            const items = data.key_points.map(p => `<li>${esc(p)}</li>`).join("");
            sections.push(block("📋 Key Points", `<ul>${items}</ul>`));
        }

        // 4. Detailed Summary
        if (data.detailed_summary) {
            sections.push(block("📝 Detailed Summary", `<p>${esc(data.detailed_summary)}</p>`));
        }

        // 5. Important Concepts
        if (data.important_concepts && data.important_concepts.length) {
            const items = data.important_concepts.map(c =>
                `<li class="term-item"><span class="term-name">${esc(c.term)}:</span> <span class="term-explanation">${esc(c.explanation)}</span></li>`
            ).join("");
            sections.push(block("📚 Important Concepts", `<ul>${items}</ul>`));
        }

        // 6. Arguments / Findings
        if (data.arguments_findings && data.arguments_findings.length) {
            const items = data.arguments_findings.map(a =>
                `<li><strong>${esc(a.argument)}</strong><br><span style="color:var(--text-muted);font-size:0.85rem">${esc(a.reasoning)}</span></li>`
            ).join("");
            sections.push(block("⚖️ Arguments & Findings", `<ul>${items}</ul>`));
        }

        // 7. Conclusion
        if (data.conclusion) {
            sections.push(block("🏁 Conclusion", `<p>${esc(data.conclusion)}</p>`));
        }

        // 8. Practical Implications
        if (data.practical_implications) {
            sections.push(block("💡 Practical Implications", `<p>${esc(data.practical_implications)}</p>`));
        }

        // Optional: Case Law
        if (data.case_law) {
            const cl = data.case_law;
            const content = [
                cl.case_name ? `<li><strong>Case:</strong> ${esc(cl.case_name)}</li>` : "",
                cl.court ? `<li><strong>Court:</strong> ${esc(cl.court)}</li>` : "",
                cl.legal_issue ? `<li><strong>Legal Issue:</strong> ${esc(cl.legal_issue)}</li>` : "",
                cl.judgment ? `<li><strong>Judgment:</strong> ${esc(cl.judgment)}</li>` : "",
                cl.legal_principle ? `<li><strong>Legal Principle:</strong> ${esc(cl.legal_principle)}</li>` : "",
            ].filter(Boolean).join("");
            sections.push(block("🔍 Case Law Extraction", `<ul>${content}</ul>`));
        }

        // Optional: Research Extraction
        if (data.research_extraction) {
            const re = data.research_extraction;
            const content = [
                re.research_problem ? `<li><strong>Research Problem:</strong> ${esc(re.research_problem)}</li>` : "",
                re.methodology ? `<li><strong>Methodology:</strong> ${esc(re.methodology)}</li>` : "",
                re.results ? `<li><strong>Results:</strong> ${esc(re.results)}</li>` : "",
                re.limitations ? `<li><strong>Limitations:</strong> ${esc(re.limitations)}</li>` : "",
            ].filter(Boolean).join("");
            sections.push(block("🔬 Research Extraction", `<ul>${content}</ul>`));
        }

        // Optional: Bullet Abstract
        if (data.bullet_abstract && data.bullet_abstract.length) {
            const items = data.bullet_abstract.map(b => `<li>${esc(b)}</li>`).join("");
            sections.push(block("⚡ Bullet Abstract", `<ul>${items}</ul>`));
        }

        resultsBody.innerHTML = sections.join("");
    }

    function block(title, content) {
        return `<div class="result-block"><h3>${title}</h3>${content}</div>`;
    }

    function esc(str) {
        if (!str) return "";
        const div = document.createElement("div");
        div.textContent = String(str);
        return div.innerHTML;
    }

    // ── Copy to Clipboard ────────────────────────────────────────────
    btnCopy.addEventListener("click", () => {
        const text = resultsBody.innerText;
        navigator.clipboard.writeText(text).then(() => {
            const orig = btnCopy.innerHTML;
            btnCopy.innerHTML = "✅ Copied!";
            setTimeout(() => { btnCopy.innerHTML = orig; }, 2000);
        }).catch(() => {
            showError("Failed to copy to clipboard.");
        });
    });

});
