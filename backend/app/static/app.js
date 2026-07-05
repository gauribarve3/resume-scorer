// DOM Elements
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('file-upload');
const fileLabel = document.getElementById('file-label');
const jdInput = document.getElementById('jd-input');
const btnAudit = document.getElementById('btn-audit');
const btnBaseline = document.getElementById('btn-baseline');

const placeholderCard = document.getElementById('placeholder-card');
const auditWorkspace = document.getElementById('audit-workspace');

const cvInitials = document.getElementById('cv-initials');
const cvName = document.getElementById('cv-name');
const cvSummary = document.getElementById('cv-summary');
const cvExperienceBullets = document.getElementById('cv-experience-bullets');

const scoreCircle = document.getElementById('score-circle');
const scoreValue = document.getElementById('score-value');
const baselineTfidf = document.getElementById('baseline-tfidf');
const baselineEmbed = document.getElementById('baseline-embed');
const chatStream = document.getElementById('chat-stream');

const actionItemsCard = document.getElementById('action-items-card');
const missingKeywordsList = document.getElementById('missing-keywords-list');
const semanticGapsList = document.getElementById('semantic-gaps-list');

// SVG Circle circumference initialization
const radius = scoreCircle.r.baseVal.value;
const circumference = radius * 2 * Math.PI;
scoreCircle.style.strokeDasharray = `${circumference} ${circumference}`;
scoreCircle.style.strokeDashoffset = circumference;

function setProgress(percent) {
    const offset = circumference - (percent / 100) * circumference;
    scoreCircle.style.strokeDashoffset = offset;
    scoreValue.textContent = `${Math.round(percent)}%`;
}

// Drag & Drop handlers
dropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropzone.classList.add('dragover');
});

dropzone.addEventListener('dragleave', () => {
    dropzone.classList.remove('dragover');
});

dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('dragover');
    
    if (e.dataTransfer.files.length > 0) {
        const file = e.dataTransfer.files[0];
        const ext = file.name.split('.').pop().toLowerCase();
        if (ext === 'pdf' || ext === 'docx' || ext === 'doc') {
            fileInput.files = e.dataTransfer.files;
            handleFileSelection(file);
        } else {
            alert('Unsupported file format. Please upload a PDF or DOCX file.');
        }
    }
});

fileInput.addEventListener('change', () => {
    if (fileInput.files.length > 0) {
        const file = fileInput.files[0];
        handleFileSelection(file);
    }
});

function handleFileSelection(file) {
    const ext = file.name.split('.').pop().toLowerCase();
    if (ext !== 'pdf' && ext !== 'docx' && ext !== 'doc') {
        alert('Unsupported file format. Please upload a PDF or DOCX file.');
        fileInput.value = '';
        fileLabel.textContent = 'No file selected';
        return;
    }
    fileLabel.textContent = `Selected: ${file.name}`;
}

// Event Listeners for actions
btnBaseline.addEventListener('click', () => runAction('baseline'));
btnAudit.addEventListener('click', () => runAction('audit'));

async function runAction(actionType) {
    const file = fileInput.files[0];
    const jdText = jdInput.value.trim();

    if (!file) {
        alert('Please upload a resume file first.');
        return;
    }
    if (!jdText) {
        alert('Please paste the job description.');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('jd_text', jdText);

    btnBaseline.disabled = true;
    btnAudit.disabled = true;
    
    if (actionType === 'baseline') {
        btnBaseline.textContent = '⏳ Analyzing...';
    } else {
        btnAudit.textContent = '⏳ Auditing...';
    }

    try {
        if (actionType === 'baseline') {
            const response = await fetch('/score', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Failed to score');
            }

            const data = await response.json();
            renderBaseline(data, file.name);
        } else {
            const response = await fetch('/audit', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Failed to audit');
            }

            const data = await response.json();
            renderAudit(data, file.name);
        }

        // Switch workspace views
        placeholderCard.style.display = 'none';
        auditWorkspace.style.display = 'block';

        // Smooth scroll down to the results
        setTimeout(() => {
            auditWorkspace.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);

    } catch (e) {
        alert(`Error: ${e.message}`);
    } finally {
        btnBaseline.disabled = false;
        btnAudit.disabled = false;
        btnBaseline.textContent = '📊 Run Baseline Match';
        btnAudit.textContent = '🔒 Run Robustness Audit';
    }
}

function renderBaseline(data, filename) {
    // 1. Render score circle (uses embedding score)
    const semScore = data.embedding_score * 100;
    setProgress(semScore);
    
    // 2. Render details
    baselineTfidf.textContent = `${Math.round(data.tfidf_score * 100)}%`;
    baselineEmbed.textContent = `${Math.round(semScore)}%`;

    // 3. Render CV initials & name
    cvName.textContent = filename.split('.')[0].replace(/_/g, ' ').replace(/-/g, ' ');
    cvInitials.textContent = cvName.textContent.charAt(0).toUpperCase();

    // 4. Render placeholders for sections
    cvSummary.textContent = "Baseline score calculated. Rerunning with full audit is recommended for robustness details.";
    cvExperienceBullets.innerHTML = '<li>Baseline match completed. Run a Full Robustness Audit to inspect positioning sensitivity, keyword stuffing resistance, and formatting stability.</li>';

    // 5. Render Action Items
    renderActionItems(data.details);

    // 6. Render default notice in chat stream
    chatStream.innerHTML = `
        <div class="chat-bubble pass">
            <div class="chat-icon">✅</div>
            <div class="chat-content">
                <h5>Baseline Match Success</h5>
                <p>Calculated keyword match and concept similarity scores. Click on 'Run Robustness Audit' to test how easily these scores shift.</p>
            </div>
        </div>
    `;
}

function renderAudit(data, filename) {
    const baseline = data.baseline;
    const sensAnalysis = data.sensitivity_analysis;
    const diagnostics = data.diagnostics;

    // 1. Calculate overall Robustness Index (average of 1 - swing)
    let swings = [];
    for (const key in sensAnalysis) {
        if (sensAnalysis[key].status === 'completed') {
            swings.push(sensAnalysis[key].embedding.max_swing);
        }
    }
    const avgSwing = swings.length > 0 ? (swings.reduce((a, b) => a + b, 0) / swings.length) : 0;
    const robustnessIdx = Math.max(0, 1 - avgSwing) * 100;

    // Set gauge values
    setProgress(robustnessIdx);
    baselineTfidf.textContent = `${Math.round(baseline.tfidf_score * 100)}%`;
    baselineEmbed.textContent = `${Math.round(baseline.embedding_score * 100)}%`;

    // 2. Render CV initials & name
    cvName.textContent = filename.split('.')[0].replace(/_/g, ' ').replace(/-/g, ' ');
    cvInitials.textContent = cvName.textContent.charAt(0).toUpperCase();
    cvSummary.textContent = "Structured CV audit completed. Showing sensitivity analysis breakdown under meaning-preserving variations.";

    // 3. Render sample bullets (simulate dynamic rendering of work experience)
    cvExperienceBullets.innerHTML = `
        <li>Baseline Concept Matching: ${Math.round(baseline.embedding_score * 100)}%</li>
        <li>Sensitivity Swings: ${Math.round(avgSwing * 100)}% deviation observed</li>
        <li>Audited Scenarios: ${swings.length} categories tested</li>
    `;

    // 4. Render Action Items
    renderActionItems(baseline.details);

    // 5. Render Diagnostics Chat Bubbles
    chatStream.innerHTML = '';
    diagnostics.forEach(diag => {
        const bubble = document.createElement('div');
        const severity = diag.severity.toLowerCase(); // 'pass', 'warning', 'critical'
        
        let emoji = '✅';
        if (severity === 'warning') emoji = '⚠️';
        if (severity === 'critical') emoji = '🚨';
        
        bubble.className = `chat-bubble ${severity}`;
        bubble.innerHTML = `
            <div class="chat-icon">${emoji}</div>
            <div class="chat-content">
                <h5>${diag.category}</h5>
                <p>${diag.message}</p>
            </div>
        `;
        chatStream.appendChild(bubble);
    });
}

function renderActionItems(details) {
    if (!details) {
        actionItemsCard.style.display = 'none';
        return;
    }
    actionItemsCard.style.display = 'block';

    // Check for errors or empty results in details
    const tfidfDetails = details.tfidf_details || {};
    const embedDetails = details.embedding_details || {};
    const errMsg = details.error || tfidfDetails.error || embedDetails.error || (details.message ? details.message : null);

    if (errMsg) {
        missingKeywordsList.innerHTML = `<span style="background:none;border:none;color:var(--accent-rose);font-weight:700;font-size:0.85rem;">⚠️ Evaluation Error: ${errMsg}</span>`;
        semanticGapsList.innerHTML = `
            <div class="gap-item" style="background:#FFF5F5;border:1px solid #FEB2B2;border-radius:8px;padding:1rem;">
                <h6 style="color:#9B2C2C;font-size:0.85rem;font-weight:700;margin-bottom:0.25rem;">Analysis Could Not Be Completed</h6>
                <p style="color:#C53030;font-size:0.8rem;line-height:1.5;">
                    The scorer returned: "<em>${errMsg}</em>".<br><br>
                    <strong>Common Causes & Solutions:</strong><br>
                    • <strong>Empty/Stopword-only Job Description</strong>: Make sure the target job description contains actual tech requirements, role responsibilities, or technical terms.<br>
                    • <strong>Scanned Resume PDF</strong>: If your PDF is scanned or image-only, the text extractor will find no selectable text. Please upload a standard text-based PDF/DOCX resume.<br>
                    • <strong>Empty Document</strong>: Confirm that both the resume and the Job Description text fields have actual readable content.
                </p>
            </div>
        `;
        return;
    }

    // 1. Render Missing Keywords
    const missingKeywords = tfidfDetails.missing_keywords || [];
    
    missingKeywordsList.innerHTML = '';
    if (missingKeywords.length > 0) {
        // Take up to 10 keywords
        missingKeywords.slice(0, 10).forEach(kw => {
            const span = document.createElement('span');
            span.textContent = kw;
            missingKeywordsList.appendChild(span);
        });
    } else {
        missingKeywordsList.innerHTML = '<span style="background:none;border:none;color:var(--text-secondary);">No missing keywords detected!</span>';
    }

    // 2. Render Semantic Gaps (Similarity < 55%)
    const reqMatches = embedDetails.requirement_matches || [];
    
    semanticGapsList.innerHTML = '';
    const lowMatches = reqMatches.filter(match => match.similarity < 0.55);

    if (lowMatches.length > 0) {
        lowMatches.forEach(match => {
            const div = document.createElement('div');
            div.className = 'gap-item';
            
            // Build standard suggestion based on the requirement content
            let suggestion = "Add a bullet point under your experience detailing how you applied this concept or tool professionally.";
            const reqText = match.requirement.toLowerCase();
            
            if (reqText.includes('year') || reqText.includes('experience')) {
                suggestion = "Specify your years of hands-on experience or duration of full-stack projects in your summary or education credentials.";
            } else if (reqText.includes('python') || reqText.includes('fastapi') || reqText.includes('backend')) {
                suggestion = "List backend frameworks (like FastAPI) in your skills and add a project description showing you built microservices.";
            } else if (reqText.includes('sql') || reqText.includes('database') || reqText.includes('postgres')) {
                suggestion = "Mention relational database design, query optimization, or database management in your project or experience details.";
            } else if (reqText.includes('ml') || reqText.includes('machine learning') || reqText.includes('embedding')) {
                suggestion = "Describe any machine learning or semantic vector search tools you have experimented with, such as HuggingFace, sentence-transformers, or PyTorch.";
            }

            div.innerHTML = `
                <h6>JD Requirement: "${match.requirement}"</h6>
                <p><strong>Recommendation:</strong> ${suggestion} <em>(Current match: ${Math.round(match.similarity * 100)}%)</em></p>
            `;
            semanticGapsList.appendChild(div);
        });
    } else {
        semanticGapsList.innerHTML = '<p style="font-size:0.85rem;color:var(--text-secondary);">Your resume has strong semantic coverage for all JD requirements!</p>';
    }
}
