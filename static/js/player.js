/* player.js — the VIEWER side.
   Announce ourselves on the signaling socket; the broadcaster answers
   with a WebRTC offer; we reply and the video starts flowing. */

(() => {
  const stage = document.querySelector('[data-role="viewer"]');
  if (!stage) return;
  const streamId = stage.dataset.streamId;

  const video = document.getElementById("remote-video");
  const stateEl = document.getElementById("player-state");
  const ICE = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };

  let pc = null;
  let broadcaster = null;

  const signal = new WebSocket(`${wsScheme}://${location.host}/ws/signal/${streamId}/`);
  const sendSignal = (obj) => signal.send(JSON.stringify(obj));

  signal.onopen = () => sendSignal({ type: "viewer-join" });

  signal.onmessage = async ({ data }) => {
    const msg = JSON.parse(data);
    switch (msg.type) {
      case "offer":
        broadcaster = msg.sender;
        await acceptOffer(msg.sdp);
        break;
      case "ice":
        if (pc && msg.candidate) await pc.addIceCandidate(msg.candidate);
        break;
      case "broadcaster-live":          // stream just started → raise our hand
        setState("Connecting to the broadcast…");
        sendSignal({ type: "viewer-join" });
        break;
      case "stream-ended":
        pc?.close();
        video.srcObject = null;
        setState("This broadcast has ended. Thanks for watching!");
        break;
    }
  };

  async function acceptOffer(sdp) {
    pc?.close();
    pc = new RTCPeerConnection(ICE);

    pc.ontrack = (e) => {
      video.srcObject = e.streams[0];
      stateEl?.classList.add("hidden");
      // Autoplay with sound is often blocked until the user interacts.
      video.play().catch(() => {
        video.muted = true;
        video.play();
        setState("");                       // hide text, keep controls
      });
    };
    pc.onicecandidate = (e) => e.candidate &&
      sendSignal({ type: "ice", target: broadcaster, candidate: e.candidate });

    await pc.setRemoteDescription(sdp);
    const answer = await pc.createAnswer();
    await pc.setLocalDescription(answer);
    sendSignal({ type: "answer", target: broadcaster, sdp: pc.localDescription });
  }

  function setState(text) {
    if (!stateEl) return;
    stateEl.textContent = text;
    stateEl.classList.toggle("hidden", !text);
  }
})();
