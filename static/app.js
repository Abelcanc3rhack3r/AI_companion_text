// Week 2 — JavaScript wiring: fetch() calls connecting the DOM to the FastAPI backend.

const transcript = document.getElementById("transcript");
const textField = document.getElementById("text-field");
const submitBtn = document.getElementById("submit-btn");
const avatarImg = document.getElementById("avatar-img");
const happinessBar = document.getElementById("happiness-bar");
const patienceBar = document.getElementById("patience-bar");
const statusDot = document.getElementById("gemini-status-dot");
const statusText = document.getElementById("gemini-status-text");
const tokenBar = document.getElementById("token-budget-bar");
const tokenText = document.getElementById("token-budget-text");

function appendMessage(text, cssClass) {
  const bubble = document.createElement("div");
  bubble.className = `msg ${cssClass}`;
  bubble.textContent = text;
  transcript.appendChild(bubble);
  transcript.scrollTop = transcript.scrollHeight;
}

async function refreshStatus() {
  try {
    const res = await fetch("/state");
    const data = await res.json();
    happinessBar.value = data.bot_state.happiness;
    patienceBar.value = data.bot_state.patience;
    if (data.gemini_connected) {
      statusDot.className = "on";
      statusText.textContent = "Gemini connected";
    } else if (data.budget_exhausted) {
      statusDot.className = "off";
      statusText.textContent = "Lifetime token budget exhausted — permanent offline mode";
    } else {
      statusDot.className = "off";
      statusText.textContent = "Offline mode (Week 1 rule engine — add GEMINI_API_KEY for full Week 3 brain)";
    }
    tokenBar.value = data.tokens_used;
    tokenBar.max = data.token_limit;
    tokenText.textContent = `${data.tokens_used.toLocaleString()} / ${data.token_limit.toLocaleString()} lifetime tokens used`;
  } catch (err) {
    statusText.textContent = "backend unreachable";
  }
}

async function sendMessage() {
  const message = textField.value.trim();
  if (!message) return;

  appendMessage(message, "user");
  textField.value = "";
  submitBtn.disabled = true;

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_input: message }),
    });
    const data = await res.json();

    appendMessage(data.reply, "bot");
    avatarImg.src = "/images/" + data.emotion + ".svg";
    happinessBar.value = data.bot_state.happiness;
    patienceBar.value = data.bot_state.patience;
    refreshStatus();
  } catch (err) {
    appendMessage("(connection error talking to server)", "system");
  } finally {
    submitBtn.disabled = false;
    textField.focus();
  }
}

submitBtn.addEventListener("click", sendMessage);
textField.addEventListener("keydown", (event) => {
  if (event.key === "Enter") sendMessage();
});

appendMessage("Companion booted up. Say hi!", "system");
refreshStatus();
