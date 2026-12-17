// =====================================================
// BUDDIES CHAT - COMPLETE CHAT + IMAGE UPLOAD SYSTEM
// =====================================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts/";

let currentUser = null;
let activeConversationId = null;
let isSending = false;
let csrfToken = "";
let selectedImage = null;
let previewObjectURL = null;

// =====================================================
// DOM ELEMENTS
// =====================================================

const messagesContainer = document.getElementById("messages");
const messageForm = document.getElementById("messageForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");

const imageInput = document.getElementById("imageInput");
const attachImageBtn = document.getElementById("attachImageBtn");
const removeImageBtn = document.getElementById("removeImageBtn");

const imagePreview = document.getElementById("imagePreview");
const imagePreviewContainer = document.getElementById("imagePreviewContainer");

const imageFileName = document.getElementById("imageFileName");
const imageFileSize = document.getElementById("imageFileSize");
const imageUploadError = document.getElementById("imageUploadError");

// =====================================================
// API REQUEST HELPER
// =====================================================

async function apiRequest(endpoint, options = {}) {
  const headers = {
    ...(options.headers || {}),
  };

  const isFormData = options.body instanceof FormData;

  if (!isFormData && options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  if (csrfToken) {
    headers["X-CSRFToken"] = csrfToken;
  }

  const response = await fetch(API_URL + endpoint, {
    ...options,
    credentials: "include",
    headers,
  });

  let result;

  try {
    result = await response.json();
  } catch {
    result = {};
  }

  if (!response.ok) {
    const error = new Error(result.message || "Something went wrong.");

    error.status = response.status;
    error.data = result;

    throw error;
  }

  return result;
}

// =====================================================
// COMPANION DISPLAY
// =====================================================

function displayCompanion(user) {
  const companionName = user.companionName || "Your Buddy";

  let companionType =
    user.activeCompanion || user.selectedCompanions?.[0] || "Friend";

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

// =====================================================
// MESSAGE USAGE DISPLAY
// =====================================================

function updateMessageUsage(usage) {
  if (!usage || !currentUser) {
    return;
  }

  const remaining = Number(usage.messagesRemaining);
  const limit = Number(usage.dailyLimit);
  const used = Number(usage.messagesUsed);

  if (
    !Number.isFinite(remaining) ||
    !Number.isFinite(limit) ||
    !Number.isFinite(used)
  ) {
    console.error("Invalid usage information:", usage);
    return;
  }

  currentUser.messagesRemaining = remaining;
  currentUser.dailyMessageLimit = limit;
  currentUser.messagesUsed = used;

  const remainingElement = document.getElementById("messagesRemaining");

  const limitElement = document.getElementById("dailyMessageLimit");

  const usageElement = document.getElementById("messageUsage");

  const progressElement = document.getElementById("messageProgress");

  if (remainingElement) {
    remainingElement.textContent = remaining;
  }

  if (limitElement) {
    limitElement.textContent = limit;
  }

  if (usageElement) {
    usageElement.textContent = `${remaining} / ${limit} messages remaining`;

    usageElement.classList.toggle("message-limit-reached", remaining <= 0);
  }

  if (progressElement) {
    const percentage = limit > 0 ? (used / limit) * 100 : 0;

    progressElement.style.width = `${Math.min(100, percentage)}%`;
  }
}

// =====================================================
// IMAGE ERROR DISPLAY
// =====================================================

function showImageError(message) {
  if (!imageUploadError) {
    return;
  }

  imageUploadError.textContent = message;

  imageUploadError.classList.add("active");
}

function clearImageError() {
  if (!imageUploadError) {
    return;
  }

  imageUploadError.textContent = "";

  imageUploadError.classList.remove("active");
}

// =====================================================
// IMAGE SIZE FORMAT
// =====================================================

function formatFileSize(bytes) {
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

// =====================================================
// IMAGE PREVIEW
// =====================================================

function clearSelectedImage() {
  selectedImage = null;

  if (previewObjectURL) {
    URL.revokeObjectURL(previewObjectURL);

    previewObjectURL = null;
  }

  if (imageInput) {
    imageInput.value = "";
  }

  if (imagePreview) {
    imagePreview.removeAttribute("src");
  }

  if (imagePreviewContainer) {
    imagePreviewContainer.classList.remove("active");
  }

  if (imageFileName) {
    imageFileName.textContent = "";
  }

  if (imageFileSize) {
    imageFileSize.textContent = "";
  }

  clearImageError();
}

function selectImage(file) {
  clearImageError();

  if (!file) {
    return;
  }

  const allowedTypes = ["image/jpeg", "image/png", "image/webp"];

  if (!allowedTypes.includes(file.type)) {
    showImageError("Only JPEG, PNG and WebP images are supported.");

    imageInput.value = "";

    return;
  }

  const MAX_SIZE = 5 * 1024 * 1024;

  if (file.size > MAX_SIZE) {
    showImageError("Your image must be 5 MB or smaller.");

    imageInput.value = "";

    return;
  }

  clearSelectedImage();

  selectedImage = file;

  previewObjectURL = URL.createObjectURL(file);

  imagePreview.src = previewObjectURL;

  imageFileName.textContent = file.name;

  imageFileSize.textContent = formatFileSize(file.size);

  imagePreviewContainer.classList.add("active");
}

// =====================================================
// IMAGE ATTACHMENT BUTTON
// =====================================================

if (attachImageBtn && imageInput) {
  attachImageBtn.addEventListener("click", () => {
    if (isSending) {
      return;
    }

    imageInput.click();
  });
}

if (imageInput) {
  imageInput.addEventListener("change", (event) => {
    const file = event.target.files[0];

    selectImage(file);
  });
}

// =====================================================
// REMOVE IMAGE BUTTON
// =====================================================

if (removeImageBtn) {
  removeImageBtn.addEventListener("click", () => {
    clearSelectedImage();
  });
}

// =====================================================
// MESSAGE RENDERING
// =====================================================

function addMessage(messageData) {
  if (!messagesContainer || !messageData) {
    return;
  }

  const welcome = messagesContainer.querySelector(".welcome-message");

  if (welcome) {
    welcome.remove();
  }

  const role = messageData.role;

  const message = document.createElement("div");

  message.classList.add("message");

  message.classList.add(role === "user" ? "user-message" : "bot-message");

  // MESSAGE TEXT

  if (messageData.content) {
    const paragraph = document.createElement("p");

    paragraph.textContent = messageData.content;

    message.appendChild(paragraph);
  }

  // MESSAGE IMAGE

  if (messageData.imageUrl) {
    const imageWrapper = document.createElement("div");

    imageWrapper.className = "chat-image-wrapper";

    const image = document.createElement("img");

    image.src = messageData.imageUrl;

    image.alt = "Uploaded chat image";

    image.loading = "lazy";

    image.style.maxWidth = "100%";

    image.style.width = "auto";

    image.style.maxHeight = "320px";

    image.style.height = "auto";

    image.style.objectFit = "contain";

    image.style.borderRadius = "12px";

    image.style.marginTop = "8px";

    image.style.display = "block";

    image.onerror = () => {
      imageWrapper.textContent =
        "This image is temporarily unavailable. Try refreshing the conversation.";
    };

    imageWrapper.appendChild(image);

    message.appendChild(imageWrapper);
  }

  messagesContainer.appendChild(message);

  messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// =====================================================
// TYPING INDICATOR
// =====================================================

function showTypingIndicator() {
  const typing = document.createElement("div");

  typing.className = "message bot-message typing-indicator";

  const paragraph = document.createElement("p");

  paragraph.textContent = "Typing...";

  typing.appendChild(paragraph);

  messagesContainer.appendChild(typing);

  messagesContainer.scrollTop = messagesContainer.scrollHeight;

  return typing;
}

// =====================================================
// LOAD USER
// =====================================================

async function loadUser() {
  const result = await apiRequest("me/");

  currentUser = result.user;

  displayCompanion(currentUser);

  updateMessageUsage({
    messagesUsed: currentUser.messagesUsed,

    dailyLimit: currentUser.dailyMessageLimit,

    messagesRemaining: currentUser.messagesRemaining,
  });

  const planElement = document.getElementById("planName");

  if (planElement) {
    planElement.textContent = `${currentUser.planName || "Free"} Plan`;
  }
}

// =====================================================
// CREATE NEW CONVERSATION
// =====================================================

async function createNewConversation() {
  const result = await apiRequest("conversations/create/", {
    method: "POST",
    body: JSON.stringify({}),
  });

  activeConversationId = result.conversation.id;

  localStorage.setItem(
    `buddiesActiveConversation_${currentUser.id}`,
    String(activeConversationId),
  );
}

// =====================================================
// LOAD CONVERSATIONS
// =====================================================

async function loadConversations() {
  const result = await apiRequest("conversations/");

  const conversations = result.conversations || [];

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

// =====================================================
// LOAD MESSAGES
// =====================================================

async function loadMessages() {
  const result = await apiRequest(
    `conversations/${activeConversationId}/messages/`,
  );

  const messages = result.messages || [];

  messagesContainer.innerHTML = "";

  if (messages.length === 0) {
    const welcome = document.createElement("div");

    welcome.className = "welcome-message";

    const avatar = document.createElement("div");

    avatar.className = "welcome-avatar";

    const image = document.createElement("img");

    image.id = "welcomeImage";

    image.alt = "Companion";

    avatar.appendChild(image);

    const heading = document.createElement("h2");

    heading.id = "welcomeName";

    heading.textContent = "Hello!";

    const paragraph = document.createElement("p");

    paragraph.textContent = "I'm glad you're here. What's on your mind today?";

    welcome.appendChild(avatar);

    welcome.appendChild(heading);

    welcome.appendChild(paragraph);

    messagesContainer.appendChild(welcome);

    displayCompanion(currentUser);

    return;
  }

  messages.forEach((message) => {
    addMessage(message);
  });
}

// =====================================================
// SEND MESSAGE
// =====================================================

async function sendMessage(event) {
  event.preventDefault();

  if (isSending) {
    return;
  }

  const content = messageInput.value.trim();

  // ALLOW IMAGE-ONLY MESSAGES

  if (!content && !selectedImage) {
    return;
  }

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

  attachImageBtn.disabled = true;

  let typing = null;

  try {
    // CREATE REQUEST BODY

    let body;

    if (selectedImage) {
      body = new FormData();

      body.append("content", content);

      body.append("image", selectedImage);
    } else {
      body = JSON.stringify({
        content: content,
      });
    }

    // SHOW TYPING INDICATOR WHILE REQUEST IS PROCESSING

    typing = showTypingIndicator();

    // SEND REQUEST

    const result = await apiRequest(
      `conversations/${activeConversationId}/send/`,
      {
        method: "POST",
        body: body,
      },
    );

    // REMOVE TYPING INDICATOR

    if (typing) {
      typing.remove();

      typing = null;
    }

    // UPDATE MESSAGE USAGE

    updateMessageUsage(result.usage);

    // DISPLAY USER MESSAGE INCLUDING IMAGE

    addMessage(result.user_message);

    // CLEAR INPUT

    messageInput.value = "";

    clearSelectedImage();

    // DISPLAY COMPANION RESPONSE

    addMessage(result.assistant_message);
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
    }

    alert(error.message);
  } finally {
    isSending = false;

    sendBtn.disabled = false;

    attachImageBtn.disabled = false;

    messageInput.focus();
  }
}

// =====================================================
// INITIALIZE CHAT
// =====================================================

async function startChat() {
  try {
    // GET CSRF TOKEN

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

    // LOAD USER

    await loadUser();

    // LOAD CONVERSATIONS

    await loadConversations();
  } catch (error) {
    console.error("Chat initialization error:", error);

    alert("Could not load your chat. Please log in again.");
  }
}

// =====================================================
// EVENT LISTENERS
// =====================================================

if (messageForm) {
  messageForm.addEventListener("submit", sendMessage);
}

document.getElementById("backDashboard")?.addEventListener("click", () => {
  window.location.href = "../DASHBOARD/index.html";
});

document.getElementById("upgradeBtn")?.addEventListener("click", () => {
  window.location.href = "../UPGRADE/index.html";
});

document.getElementById("moreBtn")?.addEventListener("click", () => {
  alert("More chat options are coming soon!");
});

// =====================================================
// START BUDDIES CHAT
// =====================================================

startChat();
