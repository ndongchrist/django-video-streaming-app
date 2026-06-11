/* chat.js — real-time chat, shared by the studio and the watch page.
   Connects to /ws/chat/<stream_id>/ ; renders incoming messages and
   keeps every "viewers watching" counter on the page in sync. */

(() => {
  const stage = document.querySelector(".stage");
  if (!stage) return;
  const streamId = stage.dataset.streamId;

  const box = document.getElementById("chat-messages");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");

  const socket = new WebSocket(
    `${wsScheme}://${location.host}/ws/chat/${streamId}/`
  );

  socket.onmessage = (e) => {
    const data = JSON.parse(e.data);

    if (data.type === "presence") {
      document.querySelectorAll("#viewer-count, .chat-presence")
        .forEach((el) => (el.textContent = data.count));
      return;
    }
    if (data.type === "error") return addSystem(data.detail);
    if (data.type !== "chat") return;

    const msg = document.createElement("div");
    msg.className = "chat-msg";
    msg.innerHTML = `
      <span class="avatar avatar-xs" style="--av:${data.color}">${data.initial}</span>
      <div><span class="chat-user ${data.is_streamer ? "chat-streamer" : ""}"></span>
      <span class="chat-text"></span></div>`;
    msg.querySelector(".chat-user").textContent = data.username;
    msg.querySelector(".chat-text").textContent = data.message;
    box.appendChild(msg);
    box.scrollTop = box.scrollHeight;
  };

  socket.onclose = () => addSystem("Chat disconnected — refresh to rejoin.");

  function addSystem(text) {
    const el = document.createElement("div");
    el.className = "chat-system";
    el.textContent = text;
    box.appendChild(el);
    box.scrollTop = box.scrollHeight;
  }

  if (form) {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const message = input.value.trim();
      if (!message || socket.readyState !== WebSocket.OPEN) return;
      socket.send(JSON.stringify({ message }));
      input.value = "";
      input.focus();
    });
  }

  box.scrollTop = box.scrollHeight; // start at newest history message
})();
