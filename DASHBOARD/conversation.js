(function () {
  const STORAGE_KEY = "buddiesConversations";
  const ACTIVE_CHAT_KEY = "buddiesActiveConversation";

  const recentChats = document.getElementById("recentChats");
  const newChatBtn = document.getElementById("newChatBtn");

  // GET SAVED CONVERSATIONS

  function getSavedConversations() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
    } catch (error) {
      console.error("Error loading conversations:", error);
      return [];
    }
  }

  // FORMAT DATE

  function formatDate(date) {
    if (!date) return "";

    return new Date(date).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    });
  }

  // OPEN CONVERSATION

  function openConversation(id) {
    localStorage.setItem(ACTIVE_CHAT_KEY, id);

    window.location.href = "../CHAT/index.html";
  }

  // DELETE CONVERSATION

  function deleteConversation(id) {
    const conversations = getSavedConversations();

    const updated = conversations.filter((chat) => chat.id !== id);

    localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));

    if (localStorage.getItem(ACTIVE_CHAT_KEY) === id) {
      localStorage.removeItem(ACTIVE_CHAT_KEY);
    }

    displayConversations();
  }

  // DISPLAY CONVERSATIONS

  function displayConversations() {
    if (!recentChats) {
      console.error("recentChats element not found!");
      return;
    }

    const conversations = getSavedConversations();

    recentChats.innerHTML = "";

    if (conversations.length === 0) {
      recentChats.innerHTML = `
        <div class="empty-chat">
          <span>💬</span>
          <h3>No conversations yet</h3>
          <p>Your conversations will appear here when you start chatting.</p>
        </div>
      `;

      return;
    }

    // Show newest conversations first
    conversations.sort((a, b) => {
      return new Date(b.updatedAt) - new Date(a.updatedAt);
    });

    conversations.slice(0, 5).forEach((conversation) => {
      const card = document.createElement("div");
      card.className = "conversation-card";

      const title = document.createElement("h3");
      title.textContent = conversation.title || "New Conversation";

      const date = document.createElement("small");
      date.textContent = formatDate(conversation.updatedAt);

      const preview = document.createElement("p");

      const messages = conversation.messages || [];
      const lastMessage = messages[messages.length - 1];

      preview.textContent = lastMessage ? lastMessage.text : "No messages yet";

      const buttons = document.createElement("div");
      buttons.className = "conversation-buttons";

      const openButton = document.createElement("button");
      openButton.textContent = "Open Chat";
      openButton.className = "open-conversation-btn";

      openButton.addEventListener("click", function () {
        openConversation(conversation.id);
      });

      const deleteButton = document.createElement("button");
      deleteButton.textContent = "Delete";
      deleteButton.className = "delete-conversation-btn";

      deleteButton.addEventListener("click", function () {
        deleteConversation(conversation.id);
      });

      buttons.appendChild(openButton);
      buttons.appendChild(deleteButton);

      card.appendChild(title);
      card.appendChild(date);
      card.appendChild(preview);
      card.appendChild(buttons);

      recentChats.appendChild(card);
    });
  }

  // NEW CHAT

  if (newChatBtn) {
    newChatBtn.addEventListener("click", function () {
      localStorage.removeItem(ACTIVE_CHAT_KEY);

      window.location.href = "../CHAT/index.html";
    });
  }

  // INITIALISE DASHBOARD

  displayConversations();

  console.log("Buddies Dashboard conversation manager loaded!");
})();
