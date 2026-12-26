// ==========================================
// BUDDIES - DASHBOARD SETTINGS
// ==========================================

(function () {
  "use strict";

  const SETTINGS_API_URL = "https://buddies-6c8q.onrender.com/api/accounts/";

  let settingsCSRFToken = null;
  let currentSettingsUser = null;

  const $ = (id) => document.getElementById(id);

  // ==========================================
  // API HELPERS
  // ==========================================

  async function getCSRFToken() {
    if (settingsCSRFToken) {
      return settingsCSRFToken;
    }

    const response = await fetch(`${SETTINGS_API_URL}csrf/`, {
      credentials: "include",
    });

    const data = await response.json();

    if (!response.ok || !data.csrfToken) {
      throw new Error("Unable to establish a secure connection.");
    }

    settingsCSRFToken = data.csrfToken;
    return settingsCSRFToken;
  }

  async function apiRequest(endpoint, method = "GET", payload = null) {
    const options = {
      method,
      credentials: "include",
      headers: {},
    };

    if (method !== "GET") {
      options.headers["Content-Type"] = "application/json";
      options.headers["X-CSRFToken"] = await getCSRFToken();
    }

    if (payload !== null) {
      options.body = JSON.stringify(payload);
    }

    const response = await fetch(`${SETTINGS_API_URL}${endpoint}`, options);

    let data;

    try {
      data = await response.json();
    } catch {
      throw new Error("The server returned an invalid response.");
    }

    if (!response.ok || data.success === false) {
      throw new Error(
        data.message || "Something went wrong. Please try again.",
      );
    }

    return data;
  }

  // ==========================================
  // MESSAGE DISPLAY
  // ==========================================

  function showMessage(elementId, message, success = false) {
    const element = $(elementId);

    if (!element) return;

    element.textContent = message;
    element.style.color = success ? "#16803c" : "#d0342c";
  }

  // ==========================================
  // NAVIGATION
  // ==========================================

  function openSettings() {
    const homeView = $("homeView");
    const settingsView = $("settingsView");

    if (homeView) homeView.hidden = true;
    if (settingsView) settingsView.hidden = false;

    $("homeNav")?.classList.remove("active");
    $("companionNav")?.classList.remove("active");
    $("settingsNav")?.classList.add("active");

    loadSettings();
  }

  function openHome() {
    const homeView = $("homeView");
    const settingsView = $("settingsView");

    if (settingsView) settingsView.hidden = true;
    if (homeView) homeView.hidden = false;

    $("settingsNav")?.classList.remove("active");
    $("homeNav")?.classList.add("active");
  }

  $("settingsNav")?.addEventListener("click", function (event) {
    event.preventDefault();
    openSettings();
  });

  $("profileBtn")?.addEventListener("click", function (event) {
    event.preventDefault();
    openSettings();
  });

  $("homeNav")?.addEventListener("click", function () {
    openHome();
  });

  // ==========================================
  // LOAD SETTINGS
  // ==========================================

  async function loadSettings() {
    try {
      const data = await apiRequest("me/");
      currentSettingsUser = data.user;

      if (!currentSettingsUser) {
        throw new Error("Unable to load your account.");
      }

      populateAccountSettings();
      populateSubscriptionSettings();
      await loadMemories();
    } catch (error) {
      console.error("Settings loading error:", error);

      showMessage("accountSettingsMessage", error.message);
    }
  }

  // ==========================================
  // ACCOUNT INFORMATION
  // ==========================================

  function populateAccountSettings() {
    if (!currentSettingsUser) return;

    $("settingsFirstName").value = currentSettingsUser.firstName || "";

    $("settingsLastName").value = currentSettingsUser.lastName || "";

    $("settingsEmail").value = currentSettingsUser.email || "";

    $("settingsDob").value = currentSettingsUser.dateOfBirth || "";

    $("settingsGender").value = currentSettingsUser.gender || "";
  }

  $("accountSettingsForm")?.addEventListener("submit", async function (event) {
    event.preventDefault();

    const firstName = $("settingsFirstName").value.trim();
    const lastName = $("settingsLastName").value.trim();
    const dateOfBirth = $("settingsDob").value;
    const gender = $("settingsGender").value;

    if (!firstName || !lastName) {
      showMessage(
        "accountSettingsMessage",
        "Please enter your first and last name.",
      );
      return;
    }

    try {
      const button = this.querySelector('button[type="submit"]');

      if (button) button.disabled = true;

      const data = await apiRequest("save-profile/", "POST", {
        firstName,
        lastName,
        dateOfBirth,
        gender,
      });

      showMessage(
        "accountSettingsMessage",
        data.message || "Profile updated successfully.",
        true,
      );

      currentSettingsUser.firstName = firstName;
      currentSettingsUser.lastName = lastName;
      currentSettingsUser.dateOfBirth = dateOfBirth;
      currentSettingsUser.gender = gender;

      // Keep existing dashboard session data in sync.
      sessionStorage.setItem("firstName", firstName);
      sessionStorage.setItem("lastName", lastName);

      if (typeof currentUser !== "undefined" && currentUser) {
        currentUser.firstName = firstName;
        currentUser.lastName = lastName;
        currentUser.dateOfBirth = dateOfBirth;
        currentUser.gender = gender;
      }
    } catch (error) {
      showMessage("accountSettingsMessage", error.message);
    } finally {
      const button = this.querySelector('button[type="submit"]');

      if (button) button.disabled = false;
    }
  });

  // ==========================================
  // CHANGE PASSWORD
  // ==========================================

  $("passwordSettingsForm")?.addEventListener("submit", async function (event) {
    event.preventDefault();

    const currentPassword = $("currentPassword").value;
    const newPassword = $("newPassword").value;
    const confirmPassword = $("confirmNewPassword").value;

    if (!currentPassword || !newPassword || !confirmPassword) {
      showMessage(
        "passwordSettingsMessage",
        "Please complete all password fields.",
      );
      return;
    }

    if (newPassword !== confirmPassword) {
      showMessage(
        "passwordSettingsMessage",
        "Your new passwords do not match.",
      );
      return;
    }

    try {
      const button = this.querySelector('button[type="submit"]');

      if (button) button.disabled = true;

      const data = await apiRequest("password/change/", "POST", {
        currentPassword,
        newPassword,
        confirmPassword,
      });

      showMessage(
        "passwordSettingsMessage",
        data.message || "Password changed successfully.",
        true,
      );

      this.reset();
    } catch (error) {
      showMessage("passwordSettingsMessage", error.message);
    } finally {
      const button = this.querySelector('button[type="submit"]');

      if (button) button.disabled = false;
    }
  });

  // ==========================================
  // SUBSCRIPTION
  // ==========================================

  function populateSubscriptionSettings() {
    if (!currentSettingsUser) return;

    $("settingsPlan").textContent =
      currentSettingsUser.planName || currentSettingsUser.plan || "Free";

    $("settingsSubscriptionStatus").textContent =
      currentSettingsUser.subscriptionStatus || "Free";

    const expiry = currentSettingsUser.subscriptionExpiresAt;

    if (expiry) {
      const date = new Date(expiry);

      $("settingsSubscriptionExpiry").textContent = isNaN(date.getTime())
        ? expiry
        : date.toLocaleDateString(undefined, {
            day: "numeric",
            month: "long",
            year: "numeric",
          });
    } else {
      $("settingsSubscriptionExpiry").textContent = "No expiry date";
    }

    $("settingsCancellationNotice").textContent =
      "To view or manage available plans, visit your subscription page.";
  }

  // ==========================================
  // MEMORY MANAGEMENT
  // ==========================================

  async function loadMemories() {
    const list = $("settingsMemoryList");

    if (!list) return;

    list.replaceChildren();

    const loading = document.createElement("p");
    loading.textContent = "Loading your memories...";
    list.appendChild(loading);

    try {
      const data = await apiRequest("memories/");

      list.replaceChildren();

      const memories = data.memories || [];

      if (memories.length === 0) {
        const empty = document.createElement("p");
        empty.textContent = "You don't have any saved memories yet.";

        list.appendChild(empty);
        return;
      }

      memories.forEach((memory) => {
        const card = document.createElement("div");
        card.className = "settings-memory-item";

        const details = document.createElement("div");

        const type = document.createElement("strong");
        type.textContent = memory.type || "Memory";

        const content = document.createElement("p");
        content.textContent = memory.content || "";

        const date = document.createElement("small");

        const parsedDate = new Date(memory.createdAt);

        date.textContent = isNaN(parsedDate.getTime())
          ? ""
          : parsedDate.toLocaleDateString();

        details.append(type, content, date);

        const deleteButton = document.createElement("button");
        deleteButton.type = "button";
        deleteButton.textContent = "Delete";
        deleteButton.className = "danger-btn";

        deleteButton.addEventListener("click", function () {
          deleteMemory(memory.id, deleteButton);
        });

        card.append(details, deleteButton);
        list.appendChild(card);
      });
    } catch (error) {
      list.replaceChildren();

      const message = document.createElement("p");
      message.textContent = error.message;

      list.appendChild(message);
    }
  }

  async function deleteMemory(memoryId, button) {
    if (!confirm("Delete this saved memory?")) return;

    try {
      button.disabled = true;

      await apiRequest(`memories/${memoryId}/delete/`, "POST", {});

      showMessage(
        "memorySettingsMessage",
        "Memory deleted successfully.",
        true,
      );

      await loadMemories();
    } catch (error) {
      button.disabled = false;

      showMessage("memorySettingsMessage", error.message);
    }
  }

  $("refreshMemoriesBtn")?.addEventListener("click", loadMemories);

  $("clearAllMemoriesBtn")?.addEventListener("click", async function () {
    if (
      !confirm(
        "Are you sure you want to clear ALL saved memories? This cannot be undone.",
      )
    ) {
      return;
    }

    try {
      this.disabled = true;

      const data = await apiRequest("memories/clear/", "POST", {});

      showMessage(
        "memorySettingsMessage",
        data.message || "All memories cleared.",
        true,
      );

      await loadMemories();
    } catch (error) {
      showMessage("memorySettingsMessage", error.message);
    } finally {
      this.disabled = false;
    }
  });

  // ==========================================
  // LOGOUT
  // ==========================================

  $("settingsLogoutBtn")?.addEventListener("click", async function () {
    if (!confirm("Are you sure you want to log out?")) {
      return;
    }

    try {
      this.disabled = true;

      await apiRequest("logout/", "POST", {});

      sessionStorage.clear();
      window.location.href = "../index.html";
    } catch (error) {
      this.disabled = false;

      alert(error.message);
    }
  });
})();
