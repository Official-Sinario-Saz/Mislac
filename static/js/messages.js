function removeEmptyPlaceholder() {
    const emptyEl = messagesList.querySelector('.empty');
    if (emptyEl) emptyEl.remove();
}

function renderMessage(data) {
    removeEmptyPlaceholder();

    const wrapper = document.createElement('div');
    wrapper.className = 'message';

    const meta = document.createElement('div');
    meta.className = 'message-meta';

    const sender = document.createElement('span');
    sender.className = 'message-sender';
    sender.textContent = data.sender_username || `User ${data.sender_id}`;

    const time = document.createElement('span');
    time.className = 'message-time';
    time.textContent = new Date(data.created_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });

    meta.appendChild(sender);
    meta.appendChild(time);

    const body = document.createElement('div');
    body.className = 'message-content';
    body.textContent = data.content;

    const avatar = document.createElement('span');
    avatar.className = 'avatar';
    avatar.textContent = sender.textContent[0].toUpperCase();
    wrapper.appendChild(avatar);
    wrapper.appendChild(meta);
    wrapper.appendChild(body);
    messagesList.appendChild(wrapper);

}

