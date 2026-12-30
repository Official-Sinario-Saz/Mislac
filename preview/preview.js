const messagesList = document.querySelector('#messages');
const form = document.querySelector('form');
const input = form.querySelector('input');
const contacts = document.querySelector('.user-list');
const conversations = new Map([
    ['Maya', ['Hey! Are you still up for a walk?', 'I found a trail by the lake.']],
    ['Leo', ['I finished the playlist for our road trip.']],
    ['Nora', ['Want to grab coffee tomorrow?']],
    ['Sam', ['Game night at eight?']]
].map(([name, lines]) => [name, lines.map(content => ({
    sender_username: name, content, created_at: new Date()
}))]));

for (const name of conversations.keys()) {
    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = '#' + name;
    const avatar = document.createElement('span');
    avatar.className = 'avatar';
    avatar.textContent = name[0];
    link.append(avatar, name);
    item.append(link);
    contacts.append(item);
}

let selected;
function openChat() {
    const name = location.hash.slice(1);
    const showContacts = name === 'contacts';
    document.querySelector('.chat-area').hidden = showContacts;
    document.querySelector('.sidebar').classList.toggle('show-contacts', showContacts);
    if (showContacts) return;
    selected = conversations.has(name) ? name : 'Maya';
    for (const link of contacts.querySelectorAll('a')) {
        link.classList.toggle('active', link.hash === '#' + selected);
    }
    document.querySelector('.chat-header-name').textContent = selected;
    document.querySelector('.chat-header-avatar').textContent = selected[0];
    messagesList.replaceChildren();
    conversations.get(selected).forEach(renderMessage);
    messagesList.scrollTop = messagesList.scrollHeight;
}
window.addEventListener('hashchange', openChat);
openChat();

form.addEventListener('submit', event => {
    event.preventDefault();
    const content = input.value.trim();
    if (!content) return;
    const message = {sender_username: 'You', content, created_at: new Date()};
    conversations.get(selected).push(message);
    renderMessage(message);
    messagesList.scrollTop = messagesList.scrollHeight;
    input.value = '';
    input.focus();
});
