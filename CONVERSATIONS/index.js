// ==========================================
// BUDDIES - ALL CONVERSATIONS
// ==========================================

const STORAGE_KEY = "buddiesConversations";
const ACTIVE_CHAT_KEY = "buddiesActiveConversation";

const conversationList = document.getElementById("conversationList");

const searchInput = document.getElementById("searchInput");

const conversationCount = document.getElementById("conversationCount");

const newChatBtn = document.getElementById("newChatBtn");

// ==========================================
// 1. GET SAVED CONVERSATIONS
// ==========================================

function getConversations() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    console.log("Dashboard conversations:", saved);
    return Array.isArray(saved) ? saved : [];
  } catch (error) {
    console.error("Error loading conversations:", error);

    return [];
  }
}

// ==========================================
// 2. SAVE CONVERSATIONS
// ==========================================

function saveConversations(conversations) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
}

// ==========================================
// 3. FORMAT DATE
// ==========================================

function formatDate(date) {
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
// 4. OPEN CONVERSATION
// ==========================================

function openConversation(id) {
  localStorage.setItem(ACTIVE_CHAT_KEY, id);

  window.location.href = "../CHAT/index.html";
}

// ==========================================
// 5. DELETE CONVERSATION
// ==========================================

function deleteConversation(id) {
  const confirmed = confirm(
    "Are you sure you want to delete this conversation?",
  );

  if (!confirmed) return;

  let conversations = getConversations();

  conversations = conversations.filter(
    (conversation) => conversation.id !== id,
  );

  saveConversations(conversations);

  // Clear active chat if deleted

  if (localStorage.getItem(ACTIVE_CHAT_KEY) === id) {
    localStorage.removeItem(ACTIVE_CHAT_KEY);
  }

  // Refresh page list

  displayConversations(searchInput.value);
}

// ==========================================
// 6. DISPLAY CONVERSATIONS
// ==========================================

function displayConversations(searchTerm = "") {
  const conversations = getConversations();

  conversationList.innerHTML = "";

  const search = searchTerm.toLowerCase().trim();

  // SEARCH FILTER

  const filteredConversations = conversations.filter((conversation) => {
    const title = (conversation.title || "").toLowerCase();

    const messages = Array.isArray(conversation.messages)
      ? conversation.messages
      : [];

    const messageMatches = messages.some((message) =>
      String(message.text || "")
        .toLowerCase()
        .includes(search),
    );

    return title.includes(search) || messageMatches;
  });

  // SORT NEWEST FIRST

  filteredConversations.sort((a, b) => {
    return new Date(b.updatedAt) - new Date(a.updatedAt);
  });

  // UPDATE COUNT

  conversationCount.textContent = `${filteredConversations.length} conversation(s)`;

  // EMPTY STATE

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

  // CREATE CARDS

  filteredConversations.forEach((conversation) => {
    const card = document.createElement("div");

    card.className = "conversation-card";

    // TITLE

    const title = document.createElement("h3");

    title.textContent = conversation.title || "New Conversation";

    // DATE

    const date = document.createElement("span");

    date.className = "conversation-date";

    date.textContent = formatDate(conversation.updatedAt);

    // PREVIEW

    const preview = document.createElement("p");

    preview.className = "conversation-preview";

    const messages = Array.isArray(conversation.messages)
      ? conversation.messages
      : [];

    const lastMessage = messages[messages.length - 1];

    preview.textContent = lastMessage
      ? lastMessage.text || "Conversation started"
      : "No messages yet.";

    // BUTTON CONTAINER

    const buttons = document.createElement("div");

    buttons.className = "card-buttons";

    // OPEN BUTTON

    const openButton = document.createElement("button");

    openButton.className = "open-btn";

    openButton.textContent = "Open Chat";

    openButton.addEventListener("click", () => {
      openConversation(conversation.id);
    });

    // DELETE BUTTON

    const deleteButton = document.createElement("button");

    deleteButton.className = "delete-btn";

    deleteButton.textContent = "Delete";

    deleteButton.addEventListener("click", () => {
      deleteConversation(conversation.id);
    });

    // ADD BUTTONS

    buttons.appendChild(openButton);

    buttons.appendChild(deleteButton);

    // BUILD CARD

    card.appendChild(title);

    card.appendChild(date);

    card.appendChild(preview);

    card.appendChild(buttons);

    conversationList.appendChild(card);
  });
}

// ==========================================
// 7. SEARCH CONVERSATIONS
// ==========================================

if (searchInput) {
  searchInput.addEventListener("input", function () {
    displayConversations(this.value);
  });
}

// ==========================================
// 8. NEW CHAT
// ==========================================

if (newChatBtn) {
  newChatBtn.addEventListener("click", function () {
    localStorage.removeItem(ACTIVE_CHAT_KEY);

    window.location.href = "../CHAT/index.html";
  });
}

// ==========================================
// 9. UPGRADE BUTTON
// ==========================================

const upgradeBtn = document.getElementById("upgradeBtn");

if (upgradeBtn) {
  upgradeBtn.addEventListener("click", function () {
    alert("Premium features are coming soon!");
  });
}

// ==========================================
// 10. INITIALISE
// ==========================================

displayConversations();

console.log("Buddies Conversations page loaded!");
