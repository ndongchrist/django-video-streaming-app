/* studio.js — the BROADCASTER side.
   1. Capture camera + mic (or screen) and preview locally.
   2. Open the signaling socket /ws/signal/<id>/.
   3. For every viewer that joins, create ONE RTCPeerConnection,
      add our tracks, send an offer addressed to that viewer only.
   Video flows browser→browser; Django only relays the handshake. */

(() => {
  const stage = document.querySelector('[data-role="broadcaster"]');
  if (!stage) return;
  const streamId = stage.dataset.streamId;

  const localVideo = document.getElementById("local-video");
  const previewHint = document.getElementById("preview-hint");
  const onair = document.getElementById("onair");
  const onairText = document.getElementById("onair-text");
  const timerEl = document.getElementById("live-timer");
  const btnGoLive = document.getElementById("btn-go-live");
  const btnEnd = document.getElementById("btn-end");
  const btnMic = document.getElementById("btn-mic");
  const btnCam = document.getElementById("btn-cam");
  const btnScreen = document.getElementById("btn-screen");
  const btnCopy = document.getElementById("btn-copy");

  const ICE = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };
  const peers = new Map();        // viewer channel name -> RTCPeerConnection
  let media = null;               // current MediaStream we broadcast
  let live = onair.dataset.live === "1";
  let myChannel = null;
  let timerStart = null;

  /* ── 1. camera preview ─────────────────────────────────────── */
  async function startCamera() {
    try {
      media = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      localVideo.srcObject = media;
      previewHint.classList.add("hidden");
      btnGoLive.disabled = false;
    } catch {
      previewHint.textContent =
        "Camera blocked. Allow camera & microphone in your browser, then reload.";
    }
  }
  btnGoLive.disabled = true;
  startCamera();

  /* ── 2. signaling socket ───────────────────────────────────── */
  const signal = new WebSocket(`${wsScheme}://${location.host}/ws/signal/${streamId}/`);
  const sendSignal = (obj) => signal.send(JSON.stringify(obj));

  signal.onmessage = async ({ data }) => {
    const msg = JSON.parse(data);
    switch (msg.type) {
      case "welcome":
        myChannel = msg.channel;
        break;
      case "viewer-join":            // a viewer arrived → call them
        if (live) await offerTo(msg.sender);
        break;
      case "answer": {
        const pc = peers.get(msg.sender);
        if (pc) await pc.setRemoteDescription(msg.sdp);
        break;
      }
      case "ice": {
        const pc = peers.get(msg.sender);
        if (pc && msg.candidate) await pc.addIceCandidate(msg.candidate);
        break;
      }
      case "peer-left":
        peers.get(msg.sender)?.close();
        peers.delete(msg.sender);
        break;
    }
  };

  /* ── 3. one peer connection per viewer ─────────────────────── */
  async function offerTo(viewerChannel) {
    const pc = new RTCPeerConnection(ICE);
    peers.set(viewerChannel, pc);

    media.getTracks().forEach((t) => pc.addTrack(t, media));
    pc.onicecandidate = (e) => e.candidate &&
      sendSignal({ type: "ice", target: viewerChannel, candidate: e.candidate });

    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    sendSignal({ type: "offer", target: viewerChannel, sdp: pc.localDescription });
  }

  /* ── go live / end ─────────────────────────────────────────── */
  btnGoLive.addEventListener("click", async () => {
    await csrfFetch(`/streams/${streamId}/start/`);
    live = true;
    onair.dataset.live = "1";
    onairText.textContent = "ON AIR";
    btnGoLive.classList.add("hidden");
    btnEnd.classList.remove("hidden");
    timerStart = Date.now();
    setInterval(tick, 1000);
    sendSignal({ type: "broadcaster-live" });   // viewers already waiting re-join
  });

  btnEnd.addEventListener("click", async () => {
    if (!confirm("End this stream for everyone?")) return;
    await csrfFetch(`/streams/${streamId}/end/`);
    sendSignal({ type: "stream-ended" });
    peers.forEach((pc) => pc.close());
    media?.getTracks().forEach((t) => t.stop());
    location.href = "/streams/mine/";
  });

  function tick() {
    const s = Math.floor((Date.now() - timerStart) / 1000);
    timerEl.textContent =
      String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
  }

  /* ── mic / camera / screen controls ────────────────────────── */
  btnMic.addEventListener("click", () => {
    const track = media?.getAudioTracks()[0];
    if (!track) return;
    track.enabled = !track.enabled;
    btnMic.textContent = track.enabled ? "Mute mic" : "Unmute mic";
    btnMic.setAttribute("aria-pressed", String(!track.enabled));
  });

  btnCam.addEventListener("click", () => {
    const track = media?.getVideoTracks()[0];
    if (!track) return;
    track.enabled = !track.enabled;
    btnCam.textContent = track.enabled ? "Hide camera" : "Show camera";
    btnCam.setAttribute("aria-pressed", String(!track.enabled));
  });

  btnScreen.addEventListener("click", async () => {
    try {
      const screen = await navigator.mediaDevices.getDisplayMedia({ video: true });
      const screenTrack = screen.getVideoTracks()[0];
      swapVideoTrack(screenTrack);
      screenTrack.onended = async () => {          // user clicked "stop sharing"
        const cam = await navigator.mediaDevices.getUserMedia({ video: true });
        swapVideoTrack(cam.getVideoTracks()[0]);
      };
    } catch { /* user cancelled the picker */ }
  });

  function swapVideoTrack(newTrack) {
    const old = media.getVideoTracks()[0];
    media.removeTrack(old); old.stop();
    media.addTrack(newTrack);
    localVideo.srcObject = media;
    // live-replace the track inside every existing peer connection
    peers.forEach((pc) =>
      pc.getSenders().find((s) => s.track?.kind === "video")?.replaceTrack(newTrack));
  }

  btnCopy?.addEventListener("click", () => {
    navigator.clipboard.writeText(document.getElementById("share-link").textContent.trim());
    btnCopy.textContent = "Copied!";
    setTimeout(() => (btnCopy.textContent = "Copy"), 1500);
  });
})();
