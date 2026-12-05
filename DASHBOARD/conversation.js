// ==========================================
// BUDDIES - DASHBOARD CONVERSATIONS
// ==========================================

(function () {
  const API_URL = "https://buddies-6c8q.onrender.com/api/accounts/";
  const recentChats = document.getElementById("recentChats");
  const newChatBtn = document.getElementById("newChatBtn");

  let currentUser = null;

  // API REQUEST

  async function apiRequest(endpoint) {
    const response = await fetch(API_URL + endpoint, {
      method: "GET",
      credentials: "include",
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "Request failed.");
    }

    return result;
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
    const storageKey = `buddiesActiveConversation_${currentUser.id}`;

    localStorage.setItem(storageKey, String(id));

    sessionStorage.removeItem("buddiesStartNewConversation");

    window.location.href = `../CHAT/index.html?conversation=${id}`;
  }

  // DISPLAY CONVERSATIONS

  async function displayConversations() {
    if (!recentChats) return;

    try {
      const userResult = await apiRequest("me/");

      currentUser = userResult.user;

      const result = await apiRequest("conversations/");

      const conversations = result.conversations;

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

      conversations.slice(0, 5).forEach((conversation) => {
        const card = document.createElement("div");

        card.className = "conversation-card";

        const title = document.createElement("h3");

        title.textContent = conversation.title || "New Conversation";

        const date = document.createElement("small");

        date.textContent = formatDate(conversation.updatedAt);

        const preview = document.createElement("p");

        preview.textContent = "Open to view your messages.";

        const openButton = document.createElement("button");

        openButton.textContent = "Open Chat";

        openButton.className = "open-conversation-btn";

        openButton.addEventListener("click", () => {
          openConversation(conversation.id);
        });

        card.appendChild(title);
        card.appendChild(date);
        card.appendChild(preview);
        card.appendChild(openButton);

        recentChats.appendChild(card);
      });
    } catch (error) {
      console.error("Conversation loading error:", error);

      recentChats.innerHTML = `
                <div class="empty-chat">
                    <h3>Unable to load conversations</h3>
                    <p>Please check your connection and try again.</p>
                </div>
            `;
    }
  }

  // NEW CHAT

  if (newChatBtn) {
    newChatBtn.addEventListener("click", () => {
      sessionStorage.setItem("buddiesStartNewConversation", "true");

      window.location.href = "../CHAT/index.html";
    });
  }

  // INITIALISE

  displayConversations();
})();
