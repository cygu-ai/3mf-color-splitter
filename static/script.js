// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const selectBtn = document.getElementById('selectBtn');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const uploadBtn = document.getElementById('uploadBtn');
const clearBtn = document.getElementById('clearBtn');
const uploadProgress = document.getElementById('uploadProgress');
const progressBar = document.getElementById('progressBar');
const statusSection = document.getElementById('statusSection');
const statusText = document.getElementById('statusText');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');
const errorMessage = document.getElementById('errorMessage');
const errorRetryBtn = document.getElementById('errorRetryBtn');
const newFileBtn = document.getElementById('newFileBtn');
const jobsList = document.getElementById('jobsList');

let selectedFile = null;
let currentTimestamp = null;

// Event Listeners
selectBtn.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        selectFileForUpload(e.target.files[0]);
    }
});

uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    if (e.dataTransfer.files.length > 0) {
        selectFileForUpload(e.dataTransfer.files[0]);
    }
});

uploadBtn.addEventListener('click', uploadAndSplit);
clearBtn.addEventListener('click', clearSelection);
newFileBtn.addEventListener('click', resetUI);
errorRetryBtn.addEventListener('click', resetUI);

// Functions
function selectFileForUpload(file) {
    if (!file.name.endsWith('.3mf')) {
        showError('Only .3mf files are supported');
        return;
    }

    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);
    fileInfo.classList.remove('hidden');
    uploadArea.classList.add('hidden');
}

function clearSelection() {
    selectedFile = null;
    fileInput.value = '';
    fileInfo.classList.add('hidden');
    uploadArea.classList.remove('hidden');
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

async function uploadAndSplit() {
    if (!selectedFile) {
        showError('No file selected');
        return;
    }

    const formData = new FormData();
    formData.append('file', selectedFile);

    showStatus('Uploading file...');

    try {
        // Upload file
        const uploadResponse = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!uploadResponse.ok) {
            const error = await uploadResponse.json();
            throw new Error(error.error || 'Upload failed');
        }

        const uploadData = await uploadResponse.json();
        updateProgress(50);
        
        // Split file
        showStatus('Splitting by color...');
        const splitResponse = await fetch('/api/split', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filepath: uploadData.filepath
            })
        });

        if (!splitResponse.ok) {
            const error = await splitResponse.json();
            throw new Error(error.error || 'Split failed');
        }

        const splitData = await splitResponse.json();
        updateProgress(100);
        currentTimestamp = splitData.timestamp;
        
        // Show results
        showResults(splitData);
        
        // Refresh jobs list
        loadJobs();
        
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred');
    }
}

function showStatus(message) {
    document.querySelector('.upload-section').classList.add('hidden');
    statusSection.classList.remove('hidden');
    resultsSection.classList.add('hidden');
    errorSection.classList.add('hidden');
    statusText.textContent = message;
    updateProgress(0);
}

function updateProgress(percent) {
    progressBar.style.width = percent + '%';
}

function showResults(data) {
    statusSection.classList.add('hidden');
    resultsSection.classList.remove('hidden');
    errorSection.classList.add('hidden');

    const summary = document.getElementById('resultsSummary');
    summary.textContent = `✅ Successfully split into ${data.total_colors} color groups`;

    const colorFilesDiv = document.getElementById('colorFiles');
    colorFilesDiv.innerHTML = '';

    data.files.forEach((file) => {
        const colorBox = createColorBox(file.color);
        const item = document.createElement('div');
        item.className = 'color-file-item';
        item.style.borderLeftColor = '#' + file.color;

        item.innerHTML = `
            <div class="color-preview">
                <div class="color-box" style="background-color: #${file.color};"></div>
                <div class="color-details">
                    <p><strong>#${file.color}</strong></p>
                    <p>${file.filename}</p>
                    <p>${file.objects} object(s)</p>
                </div>
            </div>
            <button class="btn btn-success" onclick="downloadFile('${currentTimestamp}', '${file.filename}')">
                Download
            </button>
        `;

        colorFilesDiv.appendChild(item);
    });
}

function downloadFile(timestamp, filename) {
    const link = document.createElement('a');
    link.href = `/api/download/${timestamp}/${filename}`;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

function showError(message) {
    document.querySelector('.upload-section').classList.add('hidden');
    statusSection.classList.add('hidden');
    resultsSection.classList.add('hidden');
    errorSection.classList.remove('hidden');
    errorMessage.textContent = message;
}

function resetUI() {
    document.querySelector('.upload-section').classList.remove('hidden');
    statusSection.classList.add('hidden');
    resultsSection.classList.add('hidden');
    errorSection.classList.add('hidden');
    clearSelection();
    selectedFile = null;
    currentTimestamp = null;
}

async function loadJobs() {
    try {
        const response = await fetch('/api/jobs');
        const data = await response.json();

        if (data.jobs.length === 0) {
            jobsList.innerHTML = '<p class="loading">No previous jobs</p>';
            return;
        }

        jobsList.innerHTML = '';

        data.jobs.forEach((job) => {
            const item = document.createElement('div');
            item.className = 'job-item';

            const timestamp = new Date(
                job.timestamp.substr(0, 4),
                job.timestamp.substr(4, 2) - 1,
                job.timestamp.substr(6, 2),
                job.timestamp.substr(9, 2),
                job.timestamp.substr(11, 2),
                job.timestamp.substr(13, 2)
            );

            const timeStr = timestamp.toLocaleString();

            item.innerHTML = `
                <div class="job-info">
                    <p><strong>${timeStr}</strong></p>
                    <p>${job.file_count} files</p>
                </div>
                <div class="job-actions">
                    <button class="btn btn-primary" onclick="showJobFiles('${job.timestamp}')">View</button>
                    <button class="btn btn-secondary" onclick="cleanupJob('${job.timestamp}')">Delete</button>
                </div>
            `;

            jobsList.appendChild(item);
        });
    } catch (error) {
        console.error('Error loading jobs:', error);
        jobsList.innerHTML = '<p class="loading">Error loading jobs</p>';
    }
}

async function cleanupJob(timestamp) {
    if (!confirm('Delete this job and all its files?')) {
        return;
    }

    try {
        const response = await fetch('/api/cleanup', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ timestamp })
        });

        if (response.ok) {
            loadJobs();
        }
    } catch (error) {
        console.error('Error cleaning up:', error);
    }
}

function showJobFiles(timestamp) {
    alert(`Job from: ${timestamp}\n\nAccess via /api/download/${timestamp}/`);
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadJobs();
    // Refresh jobs every 30 seconds
    setInterval(loadJobs, 30000);
});
