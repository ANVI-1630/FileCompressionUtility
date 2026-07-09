let currentTab = 'compress';
let currentTempFilename = '';

// Switch between Compress and Decompress tabs
function switchTab(tab) {
    currentTab = tab;
    
    // Toggle active tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    const activeBtn = event ? event.target : (tab === 'compress' ? document.querySelector('.tab-btn:first-child') : document.querySelector('.tab-btn:last-child'));
    if (activeBtn) activeBtn.classList.add('active');

    // Toggle active tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tab}Section`).classList.add('active');
    
    // Clear stats and action boxes
    resetStats();
}

// Helper to format bytes to human readable form
function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

// Reset performance stats layout
function resetStats() {
    document.getElementById('statOriginalSize').innerText = '-';
    document.getElementById('statProcessedSize').innerText = '-';
    document.getElementById('statSaved').innerText = '-';
    document.getElementById('resultsActionBox').style.display = 'none';
}

// Toggle password visibility
function togglePasswordVisibility(fieldId) {
    const field = document.getElementById(fieldId);
    if (field.type === "password") {
        field.type = "text";
    } else {
        field.type = "password";
    }
}

// Listeners for file upload boxes (shows chosen file name and triggers AI Advisor on compression tab)
const compressFileInput = document.getElementById("compressFileInput");
const compressFileName = document.getElementById("compressFileName");
const decompressFileInput = document.getElementById("decompressFileInput");
const decompressFileName = document.getElementById("decompressFileName");

compressFileInput.addEventListener("change", function() {
    if (this.files.length > 0) {
        const file = this.files[0];
        compressFileName.innerHTML = "📄 " + file.name + " (" + formatBytes(file.size) + ")";
        triggerAIAdvisor(file);
    } else {
        compressFileName.innerHTML = "No file selected";
        document.getElementById("aiAdvisorBox").querySelector('.ai-placeholder').style.display = 'block';
        document.getElementById("aiAdvisorBox").querySelector('.ai-results').style.display = 'none';
    }
});

decompressFileInput.addEventListener("change", function() {
    if (this.files.length > 0) {
        const file = this.files[0];
        decompressFileName.innerHTML = "📄 " + file.name + " (" + formatBytes(file.size) + ")";
    } else {
        decompressFileName.innerHTML = "No file selected";
    }
});

// Trigger AI Advisor using /analyze route
function triggerAIAdvisor(file) {
    const aiAdvisorBox = document.getElementById("aiAdvisorBox");
    const placeholder = aiAdvisorBox.querySelector('.ai-placeholder');
    const results = aiAdvisorBox.querySelector('.ai-results');
    
    placeholder.innerHTML = "🤖 AI Advisor is analyzing file content structure... Please wait.";
    placeholder.style.display = 'block';
    results.style.display = 'none';
    
    const formData = new FormData();
    formData.append("file", file);
    
    fetch("/analyze", {
        method: "POST",
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            placeholder.innerHTML = "❌ AI analysis error: " + data.error;
            return;
        }
        
        currentTempFilename = data.temp_filename; // save the temp file session
        
        // Populate results
        document.getElementById("recAlgo").innerText = data.recommended_algorithm.toUpperCase();
        document.getElementById("recRatio").innerText = data.expected_compression_ratio + "%";
        document.getElementById("recType").innerText = data.file_type;
        document.getElementById("recSecurity").innerText = data.security_recommendation;
        document.getElementById("recSuggestion").innerText = data.ai_suggestion;
        
        // Pre-select the recommended algorithm in settings
        const algoSelect = document.getElementById("algorithmSelect");
        for (let option of algoSelect.options) {
            if (option.value === data.recommended_algorithm) {
                option.selected = true;
                break;
            }
        }
        
        // Hide placeholder, show results
        placeholder.style.display = 'none';
        results.style.display = 'block';
    })
    .catch(error => {
        console.error(error);
        placeholder.innerHTML = "❌ AI Advisor failed to load recommendations.";
    });
}

// Compress form submit handler
const compressForm = document.getElementById("compressForm");
const compressBtn = document.getElementById("compressBtn");
const compressLoader = document.getElementById("compressLoader");

compressForm.addEventListener("submit", function(e) {
    e.preventDefault();
    
    // UI Loading state
    compressBtn.disabled = true;
    compressLoader.style.display = "block";
    resetStats();
    
    const formData = new FormData();
    
    // Prefer using cached temp filename to avoid re-uploading large file bytes
    if (currentTempFilename) {
        formData.append("temp_filename", currentTempFilename);
    } else {
        formData.append("file", compressFileInput.files[0]);
    }
    
    formData.append("algorithm", document.getElementById("algorithmSelect").value);
    formData.append("level", document.getElementById("levelSelect").value);
    formData.append("password", document.getElementById("encryptPassword").value);
    
    fetch("/compress", {
        method: "POST",
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        compressBtn.disabled = false;
        compressLoader.style.display = "none";
        
        if (data.error) {
            alert("Compression Error: " + data.error);
            return;
        }
        
        // Update stats
        document.getElementById('statOriginalSize').innerText = formatBytes(data.original_size);
        document.getElementById('statProcessedSize').innerText = formatBytes(data.compressed_size);
        document.getElementById('statSaved').innerText = data.saved_ratio + "%";
        
        // Update action box
        document.getElementById('resAlgorithm').innerText = data.algorithm.toUpperCase();
        document.getElementById('resEncryption').innerText = data.encrypted ? "Enabled (Secure)" : "Disabled";
        document.getElementById('resTime').innerText = data.time_taken + "s";
        
        const downloadBtn = document.getElementById('downloadBtn');
        downloadBtn.href = data.download_url;
        downloadBtn.innerText = "⬇️ Download Compressed File";
        
        document.getElementById('resultsActionBox').style.display = 'block';
    })
    .catch(error => {
        compressBtn.disabled = false;
        compressLoader.style.display = "none";
        console.error(error);
        alert("Compression request failed.");
    });
});

// Decompress form submit handler
const decompressForm = document.getElementById("decompressForm");
const decompressBtn = document.getElementById("decompressBtn");
const decompressLoader = document.getElementById("decompressLoader");

decompressForm.addEventListener("submit", function(e) {
    e.preventDefault();
    
    decompressBtn.disabled = true;
    decompressLoader.style.display = "block";
    resetStats();
    
    const formData = new FormData();
    formData.append("file", decompressFileInput.files[0]);
    formData.append("password", document.getElementById("decryptPassword").value);
    
    fetch("/decompress", {
        method: "POST",
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        decompressBtn.disabled = false;
        decompressLoader.style.display = "none";
        
        if (data.error) {
            alert("Decompression Error: " + data.error);
            return;
        }
        
        // Update stats
        document.getElementById('statOriginalSize').innerText = formatBytes(data.compressed_size);
        document.getElementById('statProcessedSize').innerText = formatBytes(data.decompressed_size);
        document.getElementById('statSaved').innerText = "N/A";
        
        // Update action box
        document.getElementById('resAlgorithm').innerText = data.algorithm.toUpperCase();
        document.getElementById('resEncryption').innerText = data.decrypted ? "Decrypted successfully" : "None";
        document.getElementById('resTime').innerText = data.time_taken + "s";
        
        const downloadBtn = document.getElementById('downloadBtn');
        downloadBtn.href = data.download_url;
        downloadBtn.innerText = "⬇️ Download Decompressed File";
        
        document.getElementById('resultsActionBox').style.display = 'block';
    })
    .catch(error => {
        decompressBtn.disabled = false;
        decompressLoader.style.display = "none";
        console.error(error);
        alert("Decompression request failed.");
    });
});

// Hide/show compression level dropdown depending on algorithm selected
document.getElementById("algorithmSelect").addEventListener("change", function() {
    const levelGroup = document.getElementById("levelGroup");
    if (this.value === "deflate") {
        levelGroup.style.display = "block";
    } else {
        levelGroup.style.display = "none";
    }
});
