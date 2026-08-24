const fileInput = document.querySelector("#file-input");
const dropZone = document.querySelector("#drop-zone");
const uploadStatus = document.querySelector("#upload-status");
const documentList = document.querySelector("#document-list");
const documentCount = document.querySelector("#document-count");
const documentFilter = document.querySelector("#document-filter");
const refreshButton = document.querySelector("#refresh-documents");
const chatForm = document.querySelector("#chat-form");
const questionInput = document.querySelector("#question-input");
const conversation = document.querySelector("#conversation");

let documents = JSON.parse(localStorage.getItem("rag-documents") || "[]");

function saveDocuments() {
  localStorage.setItem("rag-documents", JSON.stringify(documents));
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  }[character]));
}

function renderMarkdown(value) {
  const lines = escapeHtml(value).split("\n");
  const output = [];
  let listOpen = false;
  lines.forEach((line) => {
    const listItem = line.match(/^\s*[*-]\s+(.+)$/);
    const heading = line.match(/^\s*#{1,3}\s+(.+)$/);
    if (listItem) {
      if (!listOpen) { output.push("<ul>"); listOpen = true; }
      output.push(`<li>${listItem[1]}</li>`);
      return;
    }
    if (listOpen) { output.push("</ul>"); listOpen = false; }
    if (heading) {
      output.push(`<h4>${heading[1]}</h4>`);
    } else if (line.trim()) {
      output.push(`<p>${line}</p>`);
    }
  });
  if (listOpen) output.push("</ul>");
  return output.join("")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/__([^_]+?)__/g, "<strong>$1</strong>")
    .replace(/\*([^*]+?)\*/g, "<em>$1</em>")
    .replace(/`([^`]+?)`/g, "<code>$1</code>");
}

function statusClass(status) {
  return `status-${status}`;
}

function renderDocuments() {
  documentCount.textContent = documents.length;
  documentFilter.innerHTML = '<option value="">All documents</option>';
  documents.forEach((item) => {
    const option = documentFilter.ownerDocument.createElement("option");
    option.value = item.id;
    option.textContent = item.filename;
    documentFilter.appendChild(option);
  });

  if (!documents.length) {
    documentList.innerHTML = '<div class="empty-state">Your uploaded documents will appear here.</div>';
    return;
  }

  documentList.innerHTML = documents.map((item) => `
    <article class="document-item" data-id="${item.id}">
      <span class="document-name" title="${escapeHtml(item.filename)}">${escapeHtml(item.filename)}</span>
      <div class="document-meta">
        <span>${item.num_chunks || 0} chunks</span>
        <span class="${statusClass(item.status)}">${escapeHtml(item.status)}</span>
      </div>
    </article>
  `).join("");

  documentList.querySelectorAll(".document-item").forEach((item) => {
    item.addEventListener("click", () => {
      documentFilter.value = item.dataset.id;
      documentList.querySelectorAll(".document-item").forEach((entry) => entry.classList.remove("selected"));
      item.classList.add("selected");
    });
  });
}

async function loadDocuments() {
  const selectedDocument = documentFilter.value;
  try {
    const response = await fetch("/documents/");
    if (!response.ok) throw new Error("Could not load documents");
    const latestDocuments = await response.json();
    documents = latestDocuments;
    saveDocuments();
    renderDocuments();
    documentFilter.value = documents.some((item) => String(item.id) === selectedDocument) ? selectedDocument : "";
  } catch (error) {
    uploadStatus.textContent = `${error.message}. Existing documents were kept.`;
    uploadStatus.className = "upload-note error-text";
  }
}

async function uploadFile(file) {
  if (!file || !file.name.toLowerCase().endsWith(".pdf")) {
    uploadStatus.textContent = "Please choose a PDF file";
    uploadStatus.className = "upload-note error-text";
    return;
  }

  const formData = new FormData();
  formData.append("file", file);
  uploadStatus.textContent = `Uploading ${file.name}...`;
  uploadStatus.className = "upload-note";
  try {
    const response = await fetch("/documents/upload", { method: "POST", body: formData });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Upload failed");
    uploadStatus.textContent = `${file.name} is ready`;
    documents.unshift(result);
    saveDocuments();
    renderDocuments();
  } catch (error) {
    uploadStatus.textContent = error.message;
    uploadStatus.className = "upload-note error-text";
  } finally {
    fileInput.value = "";
  }
}

function addQuestion(text) {
  const message = document.createElement("div");
  message.className = "message";
  message.innerHTML = `<div class="message-question">${escapeHtml(text)}</div>`;
  conversation.appendChild(message);
}

function addAnswer(result) {
  const message = document.createElement("div");
  message.className = "message";
  const sources = (result.sources || []).map((source) => `
    <div class="source"><strong>${escapeHtml(source.filename)} / passage ${source.chunk_index + 1}</strong>${escapeHtml(source.content)}</div>
  `).join("");
  message.innerHTML = `<div class="message-label">GROUNDED ANSWER</div><div class="message-answer">${renderMarkdown(result.answer)}</div>${sources ? `<div class="sources">${sources}</div>` : ""}`;
  conversation.appendChild(message);
  conversation.scrollTop = conversation.scrollHeight;
}

async function askQuestion(question) {
  addQuestion(question);
  const loading = document.createElement("div");
  loading.className = "message loading";
  loading.textContent = "Searching your documents...";
  conversation.appendChild(loading);
  conversation.scrollTop = conversation.scrollHeight;
  document.querySelector(".send-button").disabled = true;

  try {
    const payload = { question };
    if (documentFilter.value) payload.document_id = Number(documentFilter.value);
    const response = await fetch("/chat/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Question failed");
    loading.remove();
    addAnswer(result);
  } catch (error) {
    loading.className = "message error-text";
    loading.textContent = error.message;
  } finally {
    document.querySelector(".send-button").disabled = false;
  }
}

fileInput.addEventListener("change", () => uploadFile(fileInput.files[0]));
["dragenter", "dragover"].forEach((eventName) => dropZone.addEventListener(eventName, (event) => {
  event.preventDefault();
  dropZone.classList.add("is-dragging");
}));
["dragleave", "drop"].forEach((eventName) => dropZone.addEventListener(eventName, (event) => {
  event.preventDefault();
  dropZone.classList.remove("is-dragging");
}));
dropZone.addEventListener("drop", (event) => uploadFile(event.dataTransfer.files[0]));
refreshButton.addEventListener("click", loadDocuments);
chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question) return;
  questionInput.value = "";
  askQuestion(question);
});
document.querySelectorAll("[data-question]").forEach((button) => {
  button.addEventListener("click", () => {
    questionInput.value = button.dataset.question;
    questionInput.focus();
  });
});

loadDocuments();
