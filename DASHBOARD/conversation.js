// =====================================================
// BUDDIES - DASHBOARD CONVERSATIONS 2.0
// SUBSCRIPTION-AWARE CONVERSATION MANAGEMENT
// =====================================================

(function () {
  "use strict";

  const API_URL = ["localhost", "127.0.0.1"].includes(window.location.hostname)
    ? "http://127.0.0.1:8000/api/accounts/"
    : "https://buddies-6c8q.onrender.com/api/accounts/";

  const recentChats = document.getElementById("recentChats");
  const newChatBtn = document.getElementById("newChatBtn");

  let requestVersion = 0;

  // =====================================================
  // SUBSCRIPTION ACCESS
  // =====================================================

  function getEngine() {
    return window.BuddiesFeatureAccess;
  }

  function getAuthenticatedUser() {
    if (
      typeof currentUser === "undefined" ||
      !currentUser ||
      !getEngine()?.isInitialized()
    ) {
      return null;
    }

    return currentUser;
  }

  function canOpenChat() {
    const user = getAuthenticatedUser();

    return Boolean(
      user &&
      user.activeCompanion &&
      getEngine().canAccessCompanion(user.activeCompanion),
    );
  }

  function updateConversationControls() {
    if (newChatBtn) {
      newChatBtn.disabled = !canOpenChat();
    }
  }

  // =====================================================
  // API REQUEST
  // =====================================================

  async function apiRequest(endpoint) {
    const response = await fetch(API_URL + endpoint, {
      method: "GET",
      credentials: "include",
      cache: "no-store",
    });

    if (response.status === 401) {
      if (typeof clearDashboardSubscription === "function") {
        clearDashboardSubscription();
      }

      throw new Error("Your login session has expired.");
    }

    let result;

    try {
      result = await response.json();
    } catch {
      throw new Error("The server returned an invalid response.");
    }

    if (!response.ok || result.success === false) {
      throw new Error(result.message || "Request failed.");
    }

    return result;
  }

  // =====================================================
  // EMPTY AND STATUS DISPLAY
  // =====================================================

  function showConversationStatus(title, description = "") {
    if (!recentChats) return;

    recentChats.replaceChildren();

    const container = document.createElement("div");
    container.className = "empty-chat";

    const icon = document.createElement("span");
    icon.textContent = "💬";

    const heading = document.createElement("h3");
    heading.textContent = title;

    const message = document.createElement("p");
    message.textContent = description;

    container.append(icon, heading, message);
    recentChats.appendChild(container);
  }

  // =====================================================
  // FORMAT DATE
  // =====================================================

  function formatDate(date) {
    if (!date) return "";

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      return "";
    }

    return parsedDate.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    });
  }

  // =====================================================
  // COMPANION-SPECIFIC CONVERSATION STORAGE
  // =====================================================

  function getConversationStorageKey(user) {
    if (!user?.id || !user.activeCompanion) {
      return null;
    }

    return (
      `buddiesActiveConversation_${user.id}_` +
      encodeURIComponent(user.activeCompanion)
    );
  }

  // =====================================================
  // OPEN CONVERSATION
  // =====================================================

  function openConversation(conversation) {
    const user = getAuthenticatedUser();

    if (!user || !canOpenChat()) {
      alert("Please sign in and select an accessible companion.");
      return;
    }

    if (conversation.companion !== user.activeCompanion) {
      alert("This conversation belongs to another companion.");
      return;
    }

    const id = Number(conversation.id);

    if (!Number.isSafeInteger(id) || id <= 0) {
      alert("Invalid conversation.");
      return;
    }

    const storageKey = getConversationStorageKey(user);

    if (!storageKey) return;

    localStorage.setItem(storageKey, String(id));

    sessionStorage.removeItem("buddiesStartNewConversation");

    window.location.href = `../CHAT/index.html?conversation=${encodeURIComponent(id)}`;
  }

  // =====================================================
  // CREATE CONVERSATION CARD
  // =====================================================

  function createConversationCard(conversation) {
    const card = document.createElement("div");
    card.className = "conversation-card";

    const title = document.createElement("h3");
    title.textContent = conversation.title || "New Conversation";

    const date = document.createElement("small");
    date.textContent = formatDate(conversation.updatedAt);

    const preview = document.createElement("p");
    preview.textContent = "Open to view your messages.";

    const openButton = document.createElement("button");

    openButton.type = "button";
    openButton.textContent = "Open Chat";
    openButton.className = "open-conversation-btn";

    openButton.addEventListener("click", () => {
      openConversation(conversation);
    });

    card.append(title, date, preview, openButton);

    return card;
  }

  // =====================================================
  // LOAD RECENT CONVERSATIONS
  // =====================================================

  async function displayConversations() {
    const version = ++requestVersion;

    updateConversationControls();

    if (!recentChats) return false;

    const user = getAuthenticatedUser();

    if (!user) {
      showConversationStatus(
        "Sign in to view conversations",
        "Your conversations will appear here after signing in.",
      );

      return false;
    }

    if (!canOpenChat()) {
      showConversationStatus(
        "No accessible companion",
        "Select an available companion to continue.",
      );

      return false;
    }

    const userId = user.id;
    const activeCompanion = user.activeCompanion;

    showConversationStatus(
      "Loading conversations...",
      "Retrieving your recent chats.",
    );

    try {
      const result = await apiRequest("conversations/");

      // Ignore outdated responses after a companion switch.

      if (version !== requestVersion) {
        return false;
      }

      const latestUser = getAuthenticatedUser();

      if (
        !latestUser ||
        latestUser.id !== userId ||
        latestUser.activeCompanion !== activeCompanion ||
        !canOpenChat()
      ) {
        return false;
      }

      if (result.activeCompanion !== activeCompanion) {
        throw new Error("The active companion has changed.");
      }

      if (!Array.isArray(result.conversations)) {
        throw new Error("Invalid conversation information.");
      }

      const conversations = result.conversations.filter(
        (conversation) =>
          conversation && conversation.companion === activeCompanion,
      );

      if (conversations.length === 0) {
        showConversationStatus(
          "No conversations yet",
          "Your conversations will appear here when you start chatting.",
        );

        return true;
      }

      recentChats.replaceChildren();

      conversations.slice(0, 5).forEach((conversation) => {
        recentChats.appendChild(createConversationCard(conversation));
      });

      return true;
    } catch (error) {
      if (version !== requestVersion) {
        return false;
      }

      console.error("Conversation loading error:", error);

      if (!getAuthenticatedUser()) {
        showConversationStatus("Sign in to view conversations");
      } else {
        showConversationStatus(
          "Unable to load conversations",
          "Please refresh and try again.",
        );
      }

      return false;
    } finally {
      updateConversationControls();
    }
  }

  // =====================================================
  // START NEW CHAT
  // =====================================================

  newChatBtn?.addEventListener("click", () => {
    if (!canOpenChat()) {
      alert("Please select an accessible companion.");
      return;
    }

    const user = getAuthenticatedUser();
    const storageKey = getConversationStorageKey(user);

    if (storageKey) {
      localStorage.removeItem(storageKey);
    }

    sessionStorage.setItem("buddiesStartNewConversation", "true");

    window.location.href = "../CHAT/index.html";
  });

  // =====================================================
  // DASHBOARD SYNCHRONIZATION
  // =====================================================

  window.addEventListener("buddies:dashboard-loaded", () => {
    displayConversations();
  });

  window.addEventListener("buddies:subscription-changed", () => {
    updateConversationControls();

    if (!getAuthenticatedUser() || !canOpenChat()) {
      requestVersion++;

      showConversationStatus(
        "Conversations unavailable",
        "Sign in or select an accessible companion.",
      );
    }
  });

  // =====================================================
  // PUBLIC CONVERSATION API
  // =====================================================

  window.BuddiesDashboardConversations = Object.freeze({
    refresh: displayConversations,
    canOpenChat,
    getStorageKey: getConversationStorageKey,
  });

  // =====================================================
  // INITIALIZE
  // =====================================================

  updateConversationControls();

  if (getAuthenticatedUser()) {
    displayConversations();
  }

  console.info("Buddies Dashboard Conversations 2.0 loaded.");
})();
