// ```javascript
// // =====================================================
// // BUDDIES CHAT - COMPANION-SPECIFIC CHAT + IMAGE UPLOAD
// // =====================================================

const API_URL =
  window.location.hostname === "127.0.0.1" ||
  window.location.hostname === "localhost"
    ? "http://127.0.0.1:8000/api/accounts/"
    : "https://buddies-6c8q.onrender.com/api/accounts/";

let currentUser = null;
let activeConversationId = null;
let isSending = false;
let csrfToken = "";
let selectedImage = null;
let previewObjectURL = null;

// =====================================================
// BUDDIES CHAT SUBSCRIPTION INTEGRATION 1.0
// =====================================================

function getChatFeatureAccess() {
  const engine = window.BuddiesFeatureAccess;

  if (!engine) {
    throw new Error(
      "The Buddies subscription system could not be loaded."
    );
  }

  return engine;
}



// =====================================================
// BUDDIES CHAT INTELLIGENCE 1.0
// =====================================================

let chatIntelligenceExpiryTimer = null;


function getChatIntelligenceEngine() {
  return window.BuddiesIntelligenceDisplay || null;
}


function getChatIntelligenceProfile() {
  const featureEngine = window.BuddiesFeatureAccess;

  const intelligenceEngine = getChatIntelligenceEngine();

  if (
    !currentUser ||
    !featureEngine ||
    !featureEngine.isInitialized() ||
    !intelligenceEngine
  ) {
    return null;
  }

  if (
    !featureEngine.canAccessCompanion(
      currentUser.activeCompanion
    )
  ) {
    return null;
  }

  const plan = featureEngine.getCurrentPlan();

  return {
    plan,

    tier: intelligenceEngine.getTier(plan),

    capabilities:
      intelligenceEngine.getCapabilities(plan)
  };
}


function clearChatIntelligence() {
  clearTimeout(chatIntelligenceExpiryTimer);

  chatIntelligenceExpiryTimer = null;

  [
    "chatHeaderIntelligenceBadge",
    "chatSidebarIntelligenceBadge",
    "chatIntelligenceCapabilities"
  ].forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.replaceChildren();
    }
  });

  [
    "chatHeaderIntelligenceBadge",
    "chatIntelligencePanel",
    "chatIntelligenceUpgrade"
  ].forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.hidden = true;
    }
  });

  const panel = document.getElementById(
    "chatIntelligencePanel"
  );

  if (panel) {
    panel.open = false;

    delete panel.dataset.intelligencePlan;
  }
}


function renderChatIntelligence() {
  const profile = getChatIntelligenceProfile();

  if (!profile) {
    clearChatIntelligence();
    return false;
  }

  const intelligenceEngine =
    getChatIntelligenceEngine();

  const { plan } = profile;

  const headerBadge = document.getElementById(
    "chatHeaderIntelligenceBadge"
  );

  const sidebarBadge = document.getElementById(
    "chatSidebarIntelligenceBadge"
  );

  const capabilities = document.getElementById(
    "chatIntelligenceCapabilities"
  );

  const panel = document.getElementById(
    "chatIntelligencePanel"
  );

  const upgrade = document.getElementById(
    "chatIntelligenceUpgrade"
  );

  if (headerBadge) {
    headerBadge.replaceChildren(
      intelligenceEngine.createBadge({
        plan,
        compact: true,
        showLabel: false
      })
    );

    headerBadge.hidden = false;
  }

  if (sidebarBadge) {
    sidebarBadge.replaceChildren(
      intelligenceEngine.createBadge({
        plan,
        compact: false
      })
    );
  }

  if (capabilities) {
    intelligenceEngine.renderCapabilityCard(
      capabilities,
      plan
    );
  }

  if (panel) {
    panel.hidden = false;

    panel.dataset.intelligencePlan = plan;
  }

  if (upgrade) {
    upgrade.hidden = plan === "premium";
  }

  return true;
}


function scheduleChatIntelligenceExpiry() {
  clearTimeout(chatIntelligenceExpiryTimer);

  chatIntelligenceExpiryTimer = null;

  const engine = window.BuddiesFeatureAccess;

  if (
    !currentUser ||
    !engine ||
    !engine.isInitialized() ||
    engine.getCurrentPlan() === "free"
  ) {
    return;
  }

  const state = engine.getState();

  const expiry = Date.parse(state.expiresAt);

  if (!Number.isFinite(expiry)) {
    return;
  }

  const remaining = expiry - Date.now();

  const delay = Math.min(
    Math.max(remaining + 50, 50),
    2147483647
  );

  chatIntelligenceExpiryTimer = setTimeout(() => {
    refreshChatSubscriptionDisplay();

    updateChatControls();

    scheduleChatIntelligenceExpiry();

  }, delay);
}


function refreshChatIntelligence() {
  renderChatIntelligence();

  scheduleChatIntelligenceExpiry();
}


window.BuddiesChatIntelligence = Object.freeze({
  getProfile: getChatIntelligenceProfile,

  render: renderChatIntelligence,

  refresh: refreshChatIntelligence,

  clear: clearChatIntelligence
});


function clearChatSubscription() {
  currentUser = null;
  activeConversationId = null;

  clearChatIntelligence();

  if (window.BuddiesFeatureAccess) {
    window.BuddiesFeatureAccess.reset();
  }

  if (sendBtn) {
    sendBtn.disabled = true;
  }

  if (attachImageBtn) {
    attachImageBtn.disabled = true;
  }
}


function refreshChatSubscriptionDisplay() {
  const engine = getChatFeatureAccess();

  if (!engine.isInitialized() || !currentUser) {
    clearChatIntelligence();
    return;
  }

  refreshChatIntelligence();

  const state = engine.getState();

  const planElement = document.getElementById("planName");

  if (planElement) {
    planElement.textContent = `${state.planName} Plan`;
  }

  const intelligenceElement =
    document.getElementById("intelligenceLevel");

  if (intelligenceElement) {
    intelligenceElement.textContent =
      engine.getIntelligenceName();
  }

  const expertiseElement =
    document.getElementById("expertiseLevel");

  if (expertiseElement) {
    expertiseElement.textContent =
      engine.getExpertiseLevel();
  }
}


function initializeChatSubscription(result) {
  const engine = getChatFeatureAccess();

  if (!result || !result.user || !result.user.id) {
    clearChatSubscription();

    throw new Error(
      "Your authenticated user information is unavailable."
    );
  }

  if (!engine.initialize(result)) {
    clearChatSubscription();

    throw new Error(
      "Could not initialize your subscription."
    );
  }

  currentUser = result.user;

  if (!currentUser.activeCompanion) {
    throw new Error(
      "Please select an active companion."
    );
  }

  if (!engine.canAccessCompanion(
    currentUser.activeCompanion
  )) {
    clearChatSubscription();

    throw new Error(
      "Your active companion is unavailable under your current plan."
    );
  }

  refreshChatSubscriptionDisplay();
}


function synchronizeChatMessageUsage(usage) {
  if (!usage || !currentUser) {
    return;
  }

  const engine = getChatFeatureAccess();

  const limit = Number(
    usage.dailyLimit ?? usage.dailyMessageLimit
  );

  const used = Number(usage.messagesUsed);

  const remaining = Number(usage.messagesRemaining);

  if (
    !Number.isFinite(limit) ||
    !Number.isFinite(used) ||
    !Number.isFinite(remaining) ||
    limit < 0 ||
    used < 0 ||
    remaining < 0
  ) {
    console.warn("Invalid chat message usage.");
    return;
  }

  engine.updateMessageUsage({
    success: true,

    usage: {
      dailyLimit: limit,
      dailyMessageLimit: limit,
      messagesUsed: used,
      messagesRemaining: remaining,
      canSendMessage: remaining > 0
    }
  });

  updateMessageUsage({
    dailyLimit: limit,
    messagesUsed: used,
    messagesRemaining: remaining
  });

  refreshChatSubscriptionDisplay();
}


function validateChatAccess() {
  const engine = getChatFeatureAccess();

  if (!currentUser || !engine.isInitialized()) {
    alert("Please log in to continue.");
    return false;
  }

  if (!engine.canAccessCompanion(
    currentUser.activeCompanion
  )) {
    alert(
      "This companion is unavailable under your current plan."
    );

    return false;
  }

  return true;
}


function updateChatControls() {
  const engine = window.BuddiesFeatureAccess;

  const available = Boolean(
    engine &&
    engine.isInitialized() &&
    currentUser &&
    activeConversationId &&
    engine.canAccessCompanion(
      currentUser.activeCompanion
    ) &&
    !isSending
  );

  if (sendBtn) {
    sendBtn.disabled = !available;
  }

  if (attachImageBtn) {
    attachImageBtn.disabled = !available;
  }
}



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
// COMPANION-SPECIFIC STORAGE KEY
// =====================================================

function getActiveConversationStorageKey() {
  if (!currentUser || !currentUser.activeCompanion) {
    throw new Error("Active companion is not available.");
  }

  return (
    `buddiesActiveConversation_` +
    `${currentUser.id}_` +
    `${encodeURIComponent(currentUser.activeCompanion)}`
  );
}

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

    if (response.status === 401) {
      clearChatSubscription();
    }

    const error = new Error(
      response.status === 401
        ? "Your session has expired. Please log in again."
        : result.message || "Something went wrong."
    );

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
        "This image is temporarily unavailable. " +
        "Try refreshing the conversation.";

      if (String(messageData.imageUrl).startsWith("blob:")) {
        URL.revokeObjectURL(messageData.imageUrl);
      }
    };

    image.onload = () => {
      if (String(messageData.imageUrl).startsWith("blob:")) {
        URL.revokeObjectURL(messageData.imageUrl);
      }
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

  initializeChatSubscription(result);

  displayCompanion(currentUser);

  synchronizeChatMessageUsage({
    messagesUsed: currentUser.messagesUsed,
    dailyLimit: currentUser.dailyMessageLimit,
    messagesRemaining: currentUser.messagesRemaining
  });

  refreshChatSubscriptionDisplay();
}

// =====================================================
// CREATE NEW CONVERSATION
// =====================================================

async function createNewConversation() {

  if (!validateChatAccess()) {
    throw new Error("Companion access is unavailable.");
  }

  const result = await apiRequest("conversations/create/", {
    method: "POST",
    body: JSON.stringify({}),
  });

  if (result.conversation.companion !== currentUser.activeCompanion) {
    throw new Error("The conversation was created for a different companion.");
  }

  activeConversationId = result.conversation.id;

  localStorage.setItem(
    getActiveConversationStorageKey(),
    String(activeConversationId),
  );

  return result.conversation;
}

// =====================================================
// LOAD CONVERSATIONS
// =====================================================

async function loadConversations() {

  if (!validateChatAccess()) {
    throw new Error("Companion access is unavailable.");
  }

  const result = await apiRequest("conversations/");

  const conversations = result.conversations || [];

  const activeCompanion = currentUser.activeCompanion;

  if (result.activeCompanion !== activeCompanion) {
    throw new Error("Your active companion changed. Please reload the chat.");
  }

  const storageKey = getActiveConversationStorageKey();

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

    // CHECK REQUESTED CONVERSATION

    if (requestedId) {
      active = conversations.find(
        (conversation) =>
          String(conversation.id) === requestedId &&
          conversation.companion === activeCompanion,
      );
    }

    // CHECK SAVED CONVERSATION

    if (!active && savedId) {
      active = conversations.find(
        (conversation) =>
          String(conversation.id) === savedId &&
          conversation.companion === activeCompanion,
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

  if (!validateChatAccess()) {
    throw new Error("Companion access is unavailable.");
  }

  if (!activeConversationId) {
    throw new Error("No active conversation was selected.");
  }

  const result = await apiRequest(
    `conversations/${activeConversationId}/messages/`,
  );

  if (result.companion && result.companion !== currentUser.activeCompanion) {
    throw new Error("This conversation belongs to a different companion.");
  }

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

  if (!validateChatAccess()) {
    return;
  }

  const content = messageInput.value.trim();

  if (!content && !selectedImage) {
    return;
  }

  if (!activeConversationId) {
    alert("Please wait for your conversation to load.");
    return;
  }

  if (currentUser && Number(currentUser.messagesRemaining) <= 0) {
    alert(
      "You've reached your daily message limit. " +
        "Your allowance resets tomorrow.",
    );

    return;
  }

  isSending = true;

  sendBtn.disabled = true;

  if (attachImageBtn) {
    attachImageBtn.disabled = true;
  }

  const imageToSend = selectedImage;

  let typing = null;

  try {
    // PREPARE REQUEST BODY

    let body;

    if (imageToSend) {
      body = new FormData();

      body.append("content", content);
      body.append("image", imageToSend);
    } else {
      body = JSON.stringify({
        content,
      });
    }

    // DISPLAY USER MESSAGE IMMEDIATELY

    const localImageUrl = imageToSend ? URL.createObjectURL(imageToSend) : null;

    addMessage({
      role: "user",
      content: content,
      imageUrl: localImageUrl,
    });

    // CLEAR INPUT

    messageInput.value = "";

    clearSelectedImage();

    // SHOW TYPING INDICATOR

    typing = showTypingIndicator();

    // SEND REQUEST TO BACKEND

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

    synchronizeChatMessageUsage(result.usage);

    // DISPLAY CLAUDE RESPONSE

    addMessage(result.assistant_message);
  } catch (error) {
    if (typing) {
      typing.remove();
    }

    console.error("Message error:", error);

    if (
      currentUser &&
      error.status === 429 &&
      error.data?.limitReached
    ) {
      currentUser.messagesRemaining = 0;

      synchronizeChatMessageUsage({
        messagesUsed: error.data.dailyLimit,
        dailyLimit: error.data.dailyLimit,
        messagesRemaining: 0,
      });
    }

    if (error.status === 401) {
      clearChatSubscription();

      alert(error.message);
      return;
    }

    if (error.status === 403 && error.data?.upgradeRequired) {
      try {
        await loadUser();
      } catch (subscriptionError) {
        clearChatSubscription();

        console.warn(
          "Could not refresh subscription:",
          subscriptionError
        );
      }
    }

    alert(error.message);

    // RESTORE SERVER CONVERSATION STATE

    try {
      await loadMessages();
    } catch (reloadError) {
      console.error("Could not reload messages:", reloadError);
    }
  } finally {
    isSending = false;

    updateChatControls();

    if (messageInput) {
      messageInput.focus();
    }
  }
}

// =====================================================
// INITIALIZE CHAT
// =====================================================

async function startChat() {

  clearChatSubscription();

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

    // LOAD ACTIVE COMPANION CONVERSATIONS

    await loadConversations();

    updateChatControls();

  } catch (error) {

    clearChatSubscription();

    console.error("Chat initialization error:", error);

    alert(error.message || "Could not load your chat. Please log in again.");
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

window.addEventListener(
  "buddies:subscription-changed",
  () => {
    if (
      currentUser &&
      window.BuddiesFeatureAccess?.isInitialized()
    ) {
      refreshChatSubscriptionDisplay();
    } else {
      clearChatIntelligence();
    }

    updateChatControls();
  }
);


window.addEventListener("focus", () => {
  if (currentUser) {
    refreshChatSubscriptionDisplay();

    updateChatControls();
  }
});


document.addEventListener(
  "visibilitychange",
  () => {
    if (!document.hidden && currentUser) {
      refreshChatSubscriptionDisplay();

      updateChatControls();
    }
  }
);

startChat();
// ```
