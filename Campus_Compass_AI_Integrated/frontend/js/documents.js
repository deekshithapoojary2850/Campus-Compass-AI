const pdfInput = document.getElementById("pdfUpload");
const uploadButton = document.getElementById("uploadButton");
const uploadStatus = document.getElementById("uploadStatus");
const documentList = document.getElementById("documentList");
function safeText(value) { const span = document.createElement("span"); span.textContent = value ?? ""; return span.innerHTML; }
function showUploadStatus(message, type="info") { if (uploadStatus) { uploadStatus.textContent = message; uploadStatus.className = `status-message ${type}`; } }
async function displayDocuments() {
  if (!documentList) return;
  documentList.innerHTML = '<p class="muted">Loading your documents…</p>';
  try {
    const data = await campusApi("/documents"), docs = data.documents || [];
    const count = document.getElementById("documentCount"); if (count) count.textContent = data.total_documents ?? docs.length;
    if (!docs.length) { documentList.innerHTML = '<div class="empty-state"><span>📚</span><strong>No documents uploaded yet</strong><p>Upload a text-based PDF to build your campus knowledge base.</p></div>'; return; }
    documentList.innerHTML = docs.map(doc => `<article class="document-item"><div class="document-icon">📄</div><div class="document-info"><h4>${safeText(doc.document)}</h4><p>${doc.pages ?? "—"} pages <span>•</span> ${doc.total_chunks ?? 0} searchable sections <span>•</span> ${doc.size_bytes ? (doc.size_bytes/1048576).toFixed(2)+" MB" : "PDF"}</p></div><button class="button button-danger remove-document" data-name="${safeText(doc.document)}" type="button">Remove</button></article>`).join("");
    documentList.querySelectorAll(".remove-document").forEach(button => button.addEventListener("click", async () => {
      const name = button.dataset.name; if (!confirm(`Remove ${name} from your knowledge base?`)) return; button.disabled = true;
      try { await campusApi(`/documents/${encodeURIComponent(name)}`, {method:"DELETE"}); showUploadStatus(`${name} removed successfully.`, "success"); await displayDocuments(); }
      catch(error) { showUploadStatus(error.message, "error"); button.disabled = false; }
    }));
  } catch(error) { documentList.innerHTML = `<div class="empty-state error-text">${safeText(error.message)}<p>Start the backend, then refresh this page.</p></div>`; }
}
if (uploadButton) uploadButton.addEventListener("click", async () => {
  const file = pdfInput?.files?.[0];
  if (!file) return showUploadStatus("Please select a PDF first.", "error");
  if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) return showUploadStatus("Please select a valid PDF file.", "error");
  if (file.size > 20*1024*1024) return showUploadStatus("This PDF is larger than 20 MB. Please choose a smaller file.", "error");
  const form = new FormData(); form.append("file", file); uploadButton.disabled = true; uploadButton.textContent = "Uploading…"; showUploadStatus("Uploading PDF and extracting page-level text…", "info");
  try { const result = await campusApi("/upload", {method:"POST", body:form}); showUploadStatus(`✓ ${result.document} uploaded successfully — ${result.pages} pages and ${result.chunks_added} searchable sections indexed.`, "success"); pdfInput.value=""; await displayDocuments(); }
  catch(error) { showUploadStatus(error.message || "Upload failed. Check that the backend is running.", "error"); }
  finally { uploadButton.disabled=false; uploadButton.textContent="Upload PDF"; }
});
displayDocuments();
