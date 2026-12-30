const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const messagesList = document.getElementById('messages');
const roomIdEl = document.getElementById('room-id');
const receiverIdEl = document.getElementById('receiver-id');

if (chatForm && messageInput && messagesList && roomIdEl && receiverIdEl) {
    const roomId = roomIdEl.value;
    const receiverId = parseInt(receiverIdEl.value, 10);

    if (!roomId || !Number.isInteger(receiverId)) {
        console.warn('Chat disabled: missing room or receiver');
    } else {
        const socket = io({

            withCredentials: true
        });

        const sendButton = chatForm.querySelector('button');
        sendButton.disabled = true;
        socket.on('disconnect', () => {
            sendButton.disabled = true;
            sendButton.textContent = 'Offline';
        });
        socket.on('connect', () => {
            sendButton.disabled = false;
            sendButton.textContent = 'Send';
            socket.emit('join', { room: roomId });
            socket.emit('load_history', {
                receiver_id: receiverId,
                room: roomId
            });
        });

        socket.on('joined', (data) => {
            console.log('Joined room:', data.room);
        });

        socket.on('left', (data) => {
            console.log('Left room:', data.room);
        });

        socket.on('history', (data) => {
            const messages = data.messages || [];
            messagesList.innerHTML = '';

            if (messages.length === 0) {
                const emptyEl = document.createElement('div');
                emptyEl.className = 'empty';
                emptyEl.textContent = 'No messages yet. Say hi!';
                messagesList.appendChild(emptyEl);
                return;
            }

            messages.forEach(renderMessage);

            if (messagesList.lastElementChild) {
                messagesList.lastElementChild.scrollIntoView({ behavior: 'auto' });
            }
        });

        socket.on('error', (data) => {
            const errorEl = document.createElement('div');
            errorEl.className = 'message error';
            errorEl.textContent = data.message;
            messagesList.appendChild(errorEl);
            errorEl.scrollIntoView({ behavior: 'smooth' });
        });

        chatForm.addEventListener('submit', (event) => {
            event.preventDefault();

            const content = messageInput.value.trim();
            if (!content || !socket.connected) return;

            socket.emit('send_message', {
                receiver_id: receiverId,
                content: content,
                room: roomId
            });

            messageInput.value = '';
            messageInput.focus();
        });

        socket.on('receive_message', (data) => {
            renderMessage(data);
            messagesList.scrollTop = messagesList.scrollHeight;
        });

        window.addEventListener('beforeunload', () => {
            if (socket.connected) {
                socket.emit('leave', { room: roomId });
            }
        });
    }
}