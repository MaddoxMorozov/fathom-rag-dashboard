/**
 * Fathom RAG Dashboard - Frontend JavaScript
 */

// State
let meetings = [];
let selectedMeetings = new Set();
let participants = [];

// ============================================================
// Initialization
// ============================================================

document.addEventListener('DOMContentLoaded', () => {
    loadStatus();
    loadMeetings();
    loadParticipants();
});

// ============================================================
// API Calls
// ============================================================

async function loadStatus() {
    try {
        const res = await fetch('/api/status');
        const data = await res.json();
        
        document.getElementById('totalMeetings').textContent = data.total_meetings || 0;
        document.getElementById('totalParticipants').textContent = data.total_participants || 0;
        
        if (data.last_sync) {
            const date = new Date(data.last_sync);
            document.querySelector('.status-text').textContent = `Last sync: ${date.toLocaleTimeString()}`;
        }
        
        updateSyncButton(data.is_syncing);
    } catch (err) {
        console.error('Failed to load status:', err);
    }
}

async function loadMeetings() {
    try {
        const search = document.getElementById('searchInput').value;
        const participant = document.getElementById('participantFilter').value;
        
        let url = '/api/meetings';
        const params = new URLSearchParams();
        if (search) params.append('search', search);
        if (participant) params.append('participant', participant);
        if (params.toString()) url += '?' + params.toString();
        
        const res = await fetch(url);
        const data = await res.json();
        meetings = data.meetings || [];
        
        renderMeetings();
    } catch (err) {
        console.error('Failed to load meetings:', err);
        document.getElementById('meetingList').innerHTML = `
            <div class="loading-placeholder">
                <p>❌ Failed to load meetings</p>
            </div>
        `;
    }
}

async function loadParticipants() {
    try {
        const res = await fetch('/api/participants');
        const data = await res.json();
        participants = data.participants || [];
        
        const select = document.getElementById('participantFilter');
        select.innerHTML = '<option value="">All Participants</option>';
        participants.forEach(p => {
            select.innerHTML += `<option value="${p}">${p}</option>`;
        });
    } catch (err) {
        console.error('Failed to load participants:', err);
    }
}

async function triggerSync() {
    try {
        updateSyncButton(true);
        await fetch('/api/sync', { method: 'POST' });
        
        // Poll for completion
        const pollInterval = setInterval(async () => {
            const res = await fetch('/api/status');
            const data = await res.json();
            
            if (!data.is_syncing) {
                clearInterval(pollInterval);
                updateSyncButton(false);
                loadStatus();
                loadMeetings();
                loadParticipants();
            }
        }, 2000);
    } catch (err) {
        console.error('Sync failed:', err);
        updateSyncButton(false);
    }
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const question = input.value.trim();
    
    if (!question) return;
    
    // Add user message
    addChatMessage(question, 'user');
    input.value = '';
    
    // Show loading
    const loadingId = addChatMessage('<div class="spinner visible"></div> Thinking...', 'assistant');
    
    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question: question,
                recording_ids: Array.from(selectedMeetings)
            })
        });
        
        const data = await res.json();
        
        // Replace loading with response
        document.getElementById(loadingId).innerHTML = data.answer;
    } catch (err) {
        document.getElementById(loadingId).innerHTML = '❌ Error: ' + err.message;
    }
}

async function loadTranscript(recordingId) {
    try {
        const res = await fetch(`/api/meetings/${recordingId}/transcript`);
        const data = await res.json();
        document.getElementById('modalTranscript').textContent = data.transcript;
    } catch (err) {
        document.getElementById('modalTranscript').textContent = 'Failed to load transcript.';
    }
}

// ============================================================
// Rendering
// ============================================================

function renderMeetings() {
    const container = document.getElementById('meetingList');
    
    if (meetings.length === 0) {
        container.innerHTML = `
            <div class="loading-placeholder">
                <p>📭 No meetings found</p>
                <p style="font-size: 0.875rem; margin-top: 0.5rem;">Try syncing or adjusting filters.</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = meetings.map(m => {
        const isSelected = selectedMeetings.has(m.recording_id);
        const date = m.created_at ? new Date(m.created_at).toLocaleDateString() : 'Unknown date';
        const duration = m.duration_seconds ? formatDuration(m.duration_seconds) : '--';
        const participants = (m.participants || []).slice(0, 4);
        
        return `
            <div class="meeting-card ${isSelected ? 'selected' : ''}" 
                 data-id="${m.recording_id}"
                 onclick="toggleMeeting('${m.recording_id}', event)">
                <div class="meeting-header">
                    <span class="meeting-title">${escapeHtml(m.title)}</span>
                    <input type="checkbox" class="meeting-checkbox" 
                           ${isSelected ? 'checked' : ''} 
                           onclick="event.stopPropagation(); toggleMeeting('${m.recording_id}', event)">
                </div>
                <div class="meeting-meta">
                    <span>📅 ${date}</span>
                    <span>⏱️ ${duration}</span>
                    <span>📝 ${m.chunk_count || 0} chunks</span>
                </div>
                ${participants.length > 0 ? `
                    <div class="meeting-participants">
                        ${participants.map(p => `<span class="participant-tag">${escapeHtml(p)}</span>`).join('')}
                        ${(m.participants || []).length > 4 ? `<span class="participant-tag">+${m.participants.length - 4}</span>` : ''}
                    </div>
                ` : ''}
                <button class="btn btn-secondary" style="margin-top: 0.75rem; font-size: 0.75rem; padding: 0.375rem 0.75rem;"
                        onclick="event.stopPropagation(); openModal('${m.recording_id}')">
                    📄 View Transcript
                </button>
            </div>
        `;
    }).join('');
}

function addChatMessage(content, role) {
    const container = document.getElementById('chatMessages');
    
    // Remove welcome message if present
    const welcome = container.querySelector('.chat-welcome');
    if (welcome) welcome.remove();
    
    const id = 'msg-' + Date.now();
    const div = document.createElement('div');
    div.id = id;
    div.className = `chat-message ${role}`;
    div.innerHTML = content;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
    
    return id;
}

function updateSelectedBadges() {
    const container = document.getElementById('selectedBadges');
    const count = selectedMeetings.size;
    
    if (count === 0) {
        container.innerHTML = '<span class="badge" style="background: var(--bg-tertiary); color: var(--text-secondary);">All meetings</span>';
    } else {
        container.innerHTML = `<span class="badge">${count} selected</span>`;
    }
}

function updateSyncButton(isSyncing) {
    const btn = document.getElementById('syncBtn');
    const spinner = document.getElementById('syncSpinner');
    const dot = document.querySelector('.status-dot');
    
    if (isSyncing) {
        btn.disabled = true;
        spinner.classList.add('visible');
        dot.classList.add('syncing');
    } else {
        btn.disabled = false;
        spinner.classList.remove('visible');
        dot.classList.remove('syncing');
    }
}

// ============================================================
// Interactions
// ============================================================

function toggleMeeting(id, event) {
    if (selectedMeetings.has(id)) {
        selectedMeetings.delete(id);
    } else {
        selectedMeetings.add(id);
    }
    
    renderMeetings();
    updateSelectedBadges();
}

function selectAll() {
    meetings.forEach(m => selectedMeetings.add(m.recording_id));
    renderMeetings();
    updateSelectedBadges();
}

function clearSelection() {
    selectedMeetings.clear();
    renderMeetings();
    updateSelectedBadges();
}

function filterMeetings() {
    loadMeetings();
}

function openModal(recordingId) {
    const meeting = meetings.find(m => m.recording_id === recordingId);
    if (!meeting) return;
    
    document.getElementById('modalTitle').textContent = meeting.title;
    
    const date = meeting.created_at ? new Date(meeting.created_at).toLocaleString() : 'Unknown';
    const duration = meeting.duration_seconds ? formatDuration(meeting.duration_seconds) : '--';
    const participants = (meeting.participants || []).join(', ') || 'No participants';
    
    document.getElementById('modalMeta').innerHTML = `
        <span>📅 ${date}</span>
        <span>⏱️ ${duration}</span>
        <span>👥 ${participants}</span>
    `;
    
    document.getElementById('modalTranscript').innerHTML = '<div class="spinner visible large"></div>';
    document.getElementById('meetingModal').classList.add('visible');
    
    loadTranscript(recordingId);
}

function closeModal() {
    document.getElementById('meetingModal').classList.remove('visible');
}

function handleChatKeydown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// ============================================================
// Utilities
// ============================================================

function formatDuration(seconds) {
    const mins = Math.floor(seconds / 60);
    const hrs = Math.floor(mins / 60);
    
    if (hrs > 0) {
        return `${hrs}h ${mins % 60}m`;
    }
    return `${mins}m`;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text || '';
    return div.innerHTML;
}

// Close modal on outside click
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal')) {
        closeModal();
    }
});

// Escape key closes modal
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closeModal();
    }
});
