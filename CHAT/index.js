// ```javascript
// ==========================================
// BUDDIES - COMPLETE DJANGO CHAT SYSTEM
// ==========================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts/";

let currentUser = null;
let activeConversationId = null;
let isSending = false;
let csrfToken = "";

// ==========================================
// HTML ELEMENTS
// ==========================================

const messagesContainer = document.getElementById("messages");
const messageForm = document.getElementById("messageForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");

// ==========================================
// API REQUEST
// ==========================================

async function apiRequest(endpoint, options = {}) {
  const response = await fetch(API_URL + endpoint, {
    credentials: "include",
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(csrfToken ? { "X-CSRFToken": csrfToken } : {}),
      ...options.headers,
    },
  });

  const result = await response.json();

  if (!response.ok) {
    const error = new Error(result.message || "Something went wrong.");

    error.status = response.status;
    error.data = result;

    throw error;
  }

  return result;
}

// ==========================================
// DISPLAY COMPANION
// ==========================================

function displayCompanion(user) {
  const companionName = user.companionName || "Your Buddy";

  let companionType = user.selectedCompanions?.[0] || "Friend";

  if (typeof companionType === "object" && companionType !== null) {
    companionType =
      companionType.name ||
      companionType.type ||
      companionType.title ||
      "Friend";
  }

  const companionImages = {
    "male friend": "../SIGN  UP 3/Img/male-friend.jpg",
    "female friend": "../SIGN  UP 3/Img/female-friend.jpg",
    "mother figure": "../SIGN  UP 3/Img/mother.jpg",
    "father figure": "../SIGN  UP 3/Img/father.jpg",
    guardian: "../SIGN  UP 3/Img/guardian.png",
    grandparent: "../SIGN  UP 3/Img/grandparent.jpg",
    "financial coach": "../SIGN  UP 3/Img/financial.jpg",
    motivator: "../SIGN  UP 3/Img/motivator.jpg",
    "ai assistant": "../SIGN  UP 3/Img/ai-robot.png",
    "custom ai": "../SIGN  UP 3/Img/custom-ai.png",
  };

  const image =
    companionImages[String(companionType).toLowerCase()] ||
    "../SIGN  UP 3/Img/male-friend.jpg";

  ["companionName", "headerName", "welcomeName"].forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.textContent = companionName;
    }
  });

  ["companionImage", "headerImage", "welcomeImage"].forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.src = image;
    }
  });

  const typeElement = document.getElementById("companionType");

  if (typeElement) {
    typeElement.textContent = companionType;
  }
}

// ==========================================
// UPDATE MESSAGE USAGE
// ==========================================

function updateMessageUsage(usage) {
  if (!usage || !currentUser) return;

  const remaining = Number(usage.messagesRemaining);
  const limit = Number(usage.dailyLimit);
  const used = Number(usage.messagesUsed);

  if (
    !Number.isFinite(remaining) ||
    !Number.isFinite(limit) ||
    !Number.isFinite(used)
  ) {
    console.error("Invalid message usage data:", usage);
    return;
  }

  currentUser.messagesRemaining = remaining;
  currentUser.dailyMessageLimit = limit;
  currentUser.messagesUsed = used;

  const remainingIds = [
    "messagesRemaining",
    "remainingMessages",
    "messagesLeft",
    "remainingCount",
  ];

  remainingIds.forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.textContent = remaining;
    }
  });

  const usageIds = ["messageUsage", "messagesUsage"];

  usageIds.forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.textContent = `${remaining} / ${limit} messages remaining`;
    }
  });

  const progress = document.getElementById("messageProgress");

  if (progress) {
    const percentage = limit > 0 ? (used / limit) * 100 : 0;

    progress.style.width = `${Math.min(100, percentage)}%`;
  }

  console.log("MESSAGE USAGE:", {
    used,
    limit,
    remaining,
  });
}

// ==========================================
// DISPLAY MESSAGE
// ==========================================

function addMessage(content, role) {
  if (!messagesContainer) return;

  const welcome = messagesContainer.querySelector(".welcome-message");

  if (welcome) {
    welcome.remove();
  }

  const message = document.createElement("div");

  message.classList.add("message");

  message.classList.add(role === "user" ? "user-message" : "bot-message");

  const paragraph = document.createElement("p");

  paragraph.textContent = content;

  message.appendChild(paragraph);

  messagesContainer.appendChild(message);

  messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// ==========================================
// LOAD USER
// ==========================================

async function loadUser() {
  const result = await apiRequest("me/");

  currentUser = result.user;

  displayCompanion(currentUser);

  updateMessageUsage({
    messagesUsed: currentUser.messagesUsed,

    dailyLimit: currentUser.dailyMessageLimit,

    messagesRemaining: currentUser.messagesRemaining,
  });

  console.log("Logged-in user:", currentUser.email);
}

// ==========================================
// CREATE NEW CONVERSATION
// ==========================================

async function createNewConversation() {
  const result = await apiRequest("conversations/create/", {
    method: "POST",

    body: JSON.stringify({}),
  });

  activeConversationId = result.conversation.id;

  const storageKey = `buddiesActiveConversation_${currentUser.id}`;

  localStorage.setItem(storageKey, String(activeConversationId));

  console.log("New conversation created:", activeConversationId);
}

// ==========================================
// LOAD CONVERSATIONS
// ==========================================

async function loadConversations() {
  const result = await apiRequest("conversations/");

  const conversations = result.conversations;

  const storageKey = `buddiesActiveConversation_${currentUser.id}`;

  const savedId = localStorage.getItem(storageKey);

  const urlParams = new URLSearchParams(window.location.search);

  const requestedId = urlParams.get("conversation");

  const startNew =
    sessionStorage.getItem("buddiesStartNewConversation") === "true";

  if (startNew) {
    sessionStorage.removeItem("buddiesStartNewConversation");

    await createNewConversation();
  } else {
    let active = null;

    if (requestedId) {
      active = conversations.find(
        (conversation) => String(conversation.id) === requestedId,
      );
    } else if (savedId) {
      active = conversations.find(
        (conversation) => String(conversation.id) === savedId,
      );
    }

    if (active) {
      activeConversationId = active.id;
    } else {
      await createNewConversation();
    }
  }

  localStorage.setItem(storageKey, String(activeConversationId));

  await loadMessages();
}

// ==========================================
// LOAD MESSAGES
// ==========================================

async function loadMessages() {
  const result = await apiRequest(
    `conversations/${activeConversationId}/messages/`,
  );

  const messages = result.messages;

  messagesContainer.innerHTML = "";

  if (messages.length === 0) {
    messagesContainer.innerHTML = `

      <div class="welcome-message">

        <div class="welcome-avatar">

          <img id="welcomeImage" alt="Companion">

        </div>

        <h2 id="welcomeName">Hello!</h2>

        <p>I'm glad you're here. What's on your mind today?</p>

      </div>

    `;

    displayCompanion(currentUser);

    return;
  }

  messages.forEach((message) => {
    addMessage(message.content, message.role);
  });
}

// ==========================================
// SEND MESSAGE
// ==========================================

async function sendMessage(event) {
  event.preventDefault();

  if (isSending) return;

  const content = messageInput.value.trim();

  if (!content) return;

  if (!activeConversationId) {
    alert("Please wait for your conversation to load.");

    return;
  }

  if (currentUser && Number(currentUser.messagesRemaining) <= 0) {
    alert(
      "You've reached your daily message limit. Your allowance resets tomorrow.",
    );

    return;
  }

  isSending = true;

  sendBtn.disabled = true;

  let typing = null;

  try {
    const result = await apiRequest(
      `conversations/${activeConversationId}/send/`,

      {
        method: "POST",

        body: JSON.stringify({ content }),
      },
    );

    // UPDATE COUNTER FROM DJANGO RESPONSE

    updateMessageUsage(result.usage);

    // DISPLAY USER MESSAGE

    addMessage(result.user_message.content, result.user_message.role);

    messageInput.value = "";

    // TYPING INDICATOR

    typing = document.createElement("div");

    typing.className = "message bot-message typing-indicator";

    typing.innerHTML = "<p>Typing...</p>";

    messagesContainer.appendChild(typing);

    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    await new Promise((resolve) => setTimeout(resolve, 1200));

    typing.remove();

    typing = null;

    // DISPLAY AI RESPONSE

    addMessage(result.assistant_message.content, result.assistant_message.role);

    console.log("Message sent successfully!", result.usage);
  } catch (error) {
    if (typing) {
      typing.remove();
    }

    console.error("Message error:", error);

    if (error.status === 429 && error.data?.limitReached) {
      currentUser.messagesRemaining = 0;

      updateMessageUsage({
        messagesUsed: error.data.dailyLimit,

        dailyLimit: error.data.dailyLimit,

        messagesRemaining: 0,
      });

      alert(error.message);
    } else {
      alert(error.message);
    }
  } finally {
    isSending = false;

    sendBtn.disabled = false;

    messageInput.focus();
  }
}

// ==========================================
// INITIALISE CHAT
// ==========================================

async function startChat() {
  try {
    const csrfResponse = await fetch(API_URL + "csrf/", {
      credentials: "include",
    });

    if (!csrfResponse.ok) {
      throw new Error("Could not obtain security token.");
    }

    const csrfData = await csrfResponse.json();

    csrfToken = csrfData.csrfToken;

    if (!csrfToken) {
      throw new Error("Security token not found.");
    }

    await loadUser();

    await loadConversations();

    console.log("Buddies Chat loaded successfully!");
  } catch (error) {
    console.error("Chat initialization error:", error);

    alert("Could not load your chat. Please log in again.");
  }
}

// ==========================================
// BUTTON EVENTS
// ==========================================

if (messageForm) {
  messageForm.addEventListener("submit", sendMessage);
}

document.getElementById("backDashboard")?.addEventListener("click", () => {
  window.location.href = "../DASHBOARD/index.html";
});

document.getElementById("upgradeBtn")?.addEventListener("click", () => {
  alert("Premium features are coming soon!");
});

document.getElementById("moreBtn")?.addEventListener("click", () => {
  alert("More chat options are coming soon!");
});

// ==========================================
// START
// ==========================================

startChat();
