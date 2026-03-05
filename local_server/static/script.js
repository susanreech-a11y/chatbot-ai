const chatWindow = document.getElementById('chat-window');
const textInput = document.getElementById('text-input');
const sendTextBtn = document.getElementById('send-text-btn');
const recordVoiceBtn = document.getElementById('record-voice-btn');
const stopRecordingBtn = document.getElementById('stop-recording-btn');
const audioResponse = document.getElementById('audio-response');

let mediaRecorder;
let audioChunks = [];

function addMessage(text, sender) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    messageDiv.textContent = text;
    chatWindow.appendChild(messageDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

function playAudio(base64Audio) {
    const audioData = atob(base64Audio);
    const audioArray = new Uint8Array(audioData.length);
    for (let i = 0; i < audioData.length; i++) {
        audioArray[i] = audioData.charCodeAt(i);
    }
    const audioBlob = new Blob([audioArray], { type: 'audio/mp3' });
    const audioUrl = URL.createObjectURL(audioBlob);
    audioResponse.src = audioUrl;
    audioResponse.play();
}

async function sendText(text) {
    addMessage(text, 'user');
    try {
        const response = await fetch('/voice', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ text: text })
        });
        const data = await response.json();
        addMessage(data.text, 'ai');
        if (data.audio) {
            playAudio(data.audio);
        }
    } catch (error) {
        console.error('Error:', error);
        addMessage('Error processing request', 'ai');
    }
}

async function sendAudio(audioBlob) {
    addMessage('Voice message sent', 'user');
    try {
        const response = await fetch('/voice', {
            method: 'POST',
            body: audioBlob
        });
        const data = await response.json();
        addMessage(data.text, 'ai');
        if (data.audio) {
            playAudio(data.audio);
        }
    } catch (error) {
        console.error('Error:', error);
        addMessage('Error processing audio', 'ai');
    }
}

sendTextBtn.addEventListener('click', () => {
    const text = textInput.value.trim();
    if (text) {
        sendText(text);
        textInput.value = '';
    }
});

textInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendTextBtn.click();
    }
});

recordVoiceBtn.addEventListener('click', async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(stream);
    
    mediaRecorder.ondataavailable = event => {
        audioChunks.push(event.data);
    };
    
    mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
        audioChunks = [];
        sendAudio(audioBlob);
        recordVoiceBtn.disabled = false;
        stopRecordingBtn.disabled = true;
    };
    
    mediaRecorder.start();
    recordVoiceBtn.disabled = true;
    stopRecordingBtn.disabled = false;
});

stopRecordingBtn.addEventListener('click', () => {
    mediaRecorder.stop();
});