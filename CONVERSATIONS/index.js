// ==========================================
// BUDDIES - DJANGO CONVERSATION HISTORY
// ==========================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts/";

const conversationList = document.getElementById("conversationList");
const searchInput = document.getElementById("searchInput");
const conversationCount = document.getElementById("conversationCount");
const newChatBtn = document.getElementById("newChatBtn");
const upgradeBtn = document.getElementById("upgradeBtn");

let allConversations = [];
let currentUser = null;
let csrfToken = "";

// ==========================================
// API REQUEST
// ==========================================

async function apiRequest(endpoint, options = {}) {
  const response = await fetch(API_URL + endpoint, {
    credentials: "include",
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
      ...options.headers,
    },
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.message || "Something went wrong.");
  }

  return result;
}

// ==========================================
// FORMAT DATE
// ==========================================

function formatDate(date) {
  if (!date) return "Recently";

  const formattedDate = new Date(date);

  if (isNaN(formattedDate.getTime())) {
    return "Recently";
  }

  return formattedDate.toLocaleDateString("en", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

// ==========================================
// LOAD CONVERSATIONS
// ==========================================

async function loadConversations() {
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

    const userResult = await apiRequest("me/");

    currentUser = userResult.user;

    const result = await apiRequest("conversations/");

    allConversations = result.conversations || [];

    displayConversations();

    console.log("Conversations loaded:", allConversations);
  } catch (error) {
    console.error("Conversation loading error:", error);

    conversationList.innerHTML = `
      <div class="empty-state">
        <span>⚠️</span>
        <h3>Unable to load conversations</h3>
        <p>Please check your login and connection.</p>
      </div>
    `;

    conversationCount.textContent = "Unable to load";
  }
}

// ==========================================
// OPEN CONVERSATION
// ==========================================

function openConversation(id) {
  const storageKey = `buddiesActiveConversation_${currentUser.id}`;

  localStorage.setItem(storageKey, String(id));

  sessionStorage.removeItem("buddiesStartNewConversation");

  window.location.href = `../CHAT/index.html?conversation=${encodeURIComponent(id)}`;
}

// ==========================================
// DELETE CONVERSATION
// ==========================================

async function deleteConversation(id) {
  const confirmed = confirm(
    "Are you sure you want to permanently delete this conversation?",
  );

  if (!confirmed) return;

  try {
    await apiRequest(`conversations/${id}/delete/`, {
      method: "POST",
      body: JSON.stringify({}),
    });

    allConversations = allConversations.filter(
      (conversation) => String(conversation.id) !== String(id),
    );

    displayConversations(searchInput.value);

    console.log("Conversation deleted:", id);
  } catch (error) {
    console.error("Delete error:", error);

    alert(error.message);
  }
}

// ==========================================
// DISPLAY CONVERSATIONS
// ==========================================

function displayConversations(searchTerm = "") {
  conversationList.innerHTML = "";

  const search = searchTerm.toLowerCase().trim();

  const filteredConversations = allConversations.filter((conversation) => {
    const title = (conversation.title || "").toLowerCase();

    return title.includes(search);
  });

  filteredConversations.sort((a, b) => {
    return new Date(b.updatedAt) - new Date(a.updatedAt);
  });

  conversationCount.textContent = `${filteredConversations.length} of ${allConversations.length} conversations`;

  if (filteredConversations.length === 0) {
    conversationList.innerHTML = `
      <div class="empty-state">
        <span>💬</span>

        <h3>
          ${search ? "No matching conversations" : "No conversations yet"}
        </h3>

        <p>
          ${
            search
              ? "Try another search term."
              : "Start a conversation with your buddy to see it here."
          }
        </p>
      </div>
    `;

    return;
  }

  filteredConversations.forEach((conversation) => {
    const card = document.createElement("div");

    card.className = "conversation-card";

    const title = document.createElement("h3");

    title.textContent = conversation.title || "New Conversation";

    const date = document.createElement("span");

    date.className = "conversation-date";

    date.textContent = formatDate(conversation.updatedAt);

    const preview = document.createElement("p");

    preview.className = "conversation-preview";

    preview.textContent = "Open to view your messages.";

    const buttons = document.createElement("div");

    buttons.className = "card-buttons";

    const openButton = document.createElement("button");

    openButton.className = "open-btn";

    openButton.textContent = "Open Chat";

    openButton.addEventListener("click", () => {
      openConversation(conversation.id);
    });

    const deleteButton = document.createElement("button");

    deleteButton.className = "delete-btn";

    deleteButton.textContent = "Delete";

    deleteButton.addEventListener("click", () => {
      deleteConversation(conversation.id);
    });

    buttons.appendChild(openButton);

    buttons.appendChild(deleteButton);

    card.appendChild(title);

    card.appendChild(date);

    card.appendChild(preview);

    card.appendChild(buttons);

    conversationList.appendChild(card);
  });
}

// ==========================================
// SEARCH
// ==========================================

if (searchInput) {
  searchInput.addEventListener("input", function () {
    displayConversations(this.value);
  });
}

// ==========================================
// NEW CHAT
// ==========================================

if (newChatBtn) {
  newChatBtn.addEventListener("click", function () {
    sessionStorage.setItem("buddiesStartNewConversation", "true");

    window.location.href = "../CHAT/index.html";
  });
}

// ==========================================
// UPGRADE BUTTON
// ==========================================

if (upgradeBtn) {
  upgradeBtn.addEventListener("click", function () {
    alert("Premium features are coming soon!");
  });
}

// ==========================================
// INITIALISE
// ==========================================

loadConversations();

console.log("Buddies Conversation History loaded!");