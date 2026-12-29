// ==========================================
// BUDDIES - DASHBOARD SETTINGS
// ==========================================

(function () {
  "use strict";

  const SETTINGS_API_URL =
    ["localhost", "127.0.0.1"].includes(window.location.hostname)
      ? "http://127.0.0.1:8000/api/accounts/"
      : "https://buddies-6c8q.onrender.com/api/accounts/";

  let settingsCSRFToken = null;
  let currentSettingsUser = null;
  let settingsLoaded = false;
  let loadingSettings = false;
  let memoryRequestVersion = 0;

  const $ = (id) => document.getElementById(id);

  // =====================================================
  // BUDDIES SETTINGS SUBSCRIPTION INTEGRATION 1.0
  // =====================================================

  function getSettingsFeatureAccess() {
    return window.BuddiesFeatureAccess;
  }

  function settingsIsAuthenticated() {
    return Boolean(
      currentSettingsUser &&
      getSettingsFeatureAccess()?.isInitialized()
    );
  }

  function clearSettingsSubscription() {
    clearSettingsIntelligence();

    memoryRequestVersion++;

    currentSettingsUser = null;
    settingsCSRFToken = null;
    settingsLoaded = false;

    [
      "settingsFirstName",
      "settingsLastName",
      "settingsEmail",
      "settingsDob",
      "settingsGender",
    ].forEach((id) => {
      const field = $(id);

      if (field) {
        field.value = "";
      }
    });

    $("passwordSettingsForm")?.reset();

    [
      "settingsPlan",
      "settingsSubscriptionStatus",
      "settingsSubscriptionExpiry",
    ].forEach((id) => {
      const element = $(id);

      if (element) {
        element.textContent = "Not signed in";
      }
    });

    const notice = $("settingsCancellationNotice");

    if (notice) {
      notice.textContent = "Please sign in to view your subscription.";
    }

    const memories = $("settingsMemoryList");

    if (memories) {
      memories.textContent = "Sign in to view your saved memories.";
    }

    updateSettingsControls();
  }

  function handleSettingsAuthenticationFailure() {
    clearSettingsSubscription();

    if (typeof clearDashboardSubscription === "function") {
      clearDashboardSubscription();
    } else {
      getSettingsFeatureAccess()?.reset();
    }
  }

  function updateSettingsControls() {
    const authenticated = settingsIsAuthenticated();

    [
      "accountSettingsForm",
      "passwordSettingsForm",
    ].forEach((id) => {
      const form = $(id);

      if (!form) return;

      form.querySelectorAll(
        "button, input, select, textarea"
      ).forEach((element) => {
        element.disabled =
          !authenticated || element.id === "settingsEmail";
      });
    });

    [
      "refreshMemoriesBtn",
      "clearAllMemoriesBtn",
      "togglePasswordEditor",
      "settingsLogoutBtn",
    ].forEach((id) => {
      const button = $(id);

      if (button) {
        button.disabled = !authenticated;
      }
    });
  }

  function synchronizeSettingsUser() {
    if (
      typeof currentUser === "undefined" ||
      !currentUser ||
      !getSettingsFeatureAccess()?.isInitialized()
    ) {
      clearSettingsSubscription();
      return false;
    }

    currentSettingsUser = currentUser;

    populateAccountSettings();
    populateSubscriptionSettings();
    updateSettingsControls();

    return true;
  }


  // ==========================================
  // API HELPERS
  // ==========================================

  async function getCSRFToken() {
    const version = getDashboardAuthVersion();

    assertDashboardSession(version);

    const response = await fetch(`${SETTINGS_API_URL}csrf/`, {
      credentials: "include",
    });

    if (response.status === 401) {
      handleSettingsAuthenticationFailure();
      throw new Error("Your login session has expired.");
    }

    const data = await response.json();

    if (!response.ok || !data.csrfToken) {
      throw new Error("Unable to establish a secure connection.");
    }

    assertDashboardSession(version);

    settingsCSRFToken = data.csrfToken;

    return settingsCSRFToken;
  }

  async function apiRequest(endpoint, method = "GET", payload = null) {
    if (!settingsIsAuthenticated()) {
      throw new Error("Please sign in to continue.");
    }

    const version = getDashboardAuthVersion();

    assertDashboardSession(version);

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

    assertDashboardSession(version);

    const response = await fetch(`${SETTINGS_API_URL}${endpoint}`, options);

    assertDashboardSession(version);

    if (response.status === 401) {
      handleSettingsAuthenticationFailure();

      throw new Error(
        "Your login session has expired. Please log in again."
      );
    }

    let data;

    try {
      data = await response.json();
    } catch {
      throw new Error("The server returned an invalid response.");
    }

    assertDashboardSession(version);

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

  function clearMessage(elementId) {
    const element = $(elementId);

    if (element) {
      element.textContent = "";
    }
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

  $("homeNav")?.addEventListener("click", function (event) {
    event.preventDefault();
    openHome();
  });

  // ==========================================
  // LOAD SETTINGS
  // ==========================================

  async function loadSettings() {
    if (loadingSettings) return;

    loadingSettings = true;

    try {
      if (typeof loadDashboard !== "function") {
        throw new Error("Dashboard account service is unavailable.");
      }

      const loaded = await loadDashboard();

      if (!loaded && !settingsIsAuthenticated()) {
        throw new Error("Unable to load your account.");
      }

      if (!synchronizeSettingsUser()) {
        throw new Error("Please sign in to view your settings.");
      }

      await loadMemories();

      settingsLoaded = settingsIsAuthenticated();
    } catch (error) {
      console.error("Settings loading error:", error);

      showMessage("accountSettingsMessage", error.message);
    } finally {
      loadingSettings = false;
    }
  }

  // ==========================================
  // ACCOUNT INFORMATION
  // ==========================================

  function populateAccountSettings() {
    if (!currentSettingsUser) return;

    const user = currentSettingsUser;

    if ($("settingsFirstName")) {
      $("settingsFirstName").value = user.firstName || "";
    }

    if ($("settingsLastName")) {
      $("settingsLastName").value = user.lastName || "";
    }

    if ($("settingsEmail")) {
      $("settingsEmail").value = user.email || "";
    }

    if ($("settingsDob")) {
      $("settingsDob").value = user.dateOfBirth || "";
    }

    if ($("settingsGender")) {
      $("settingsGender").value = user.gender || "";
    }
  }

  $("accountSettingsForm")?.addEventListener("submit", async function (event) {
    event.preventDefault();

    clearMessage("accountSettingsMessage");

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

    const button = this.querySelector('button[type="submit"]');

    try {
      if (button) {
        button.disabled = true;
        button.textContent = "Saving...";
      }

      const data = await apiRequest("save-profile/", "POST", {
        firstName,
        lastName,
        dateOfBirth,
        gender,
      });

      currentSettingsUser.firstName = firstName;
      currentSettingsUser.lastName = lastName;
      currentSettingsUser.dateOfBirth = dateOfBirth;
      currentSettingsUser.gender = gender;

      sessionStorage.setItem("firstName", firstName);
      sessionStorage.setItem("lastName", lastName);

      if (typeof currentUser !== "undefined" && currentUser) {
        currentUser.firstName = firstName;
        currentUser.lastName = lastName;
        currentUser.dateOfBirth = dateOfBirth;
        currentUser.gender = gender;
      }

      if ($("userName")) {
        $("userName").textContent = firstName;
      }

      showMessage(
        "accountSettingsMessage",
        data.message || "Profile updated successfully.",
        true,
      );
    } catch (error) {
      showMessage("accountSettingsMessage", error.message);
    } finally {
      if (button) {
        button.disabled = !settingsIsAuthenticated();
        button.textContent = "Save Changes";
      }
    }
  });

  // ==========================================
  // PASSWORD EDITOR
  // ==========================================

  function initializePasswordEditor() {
    const form = $("passwordSettingsForm");

    if (!form) return;

    const card = form.closest(".settings-card");

    if (!card) return;

    const heading = card.querySelector(".settings-card-heading");

    if (!heading) return;

    // Hide password fields initially.

    form.hidden = true;

    const toggleButton = document.createElement("button");

    toggleButton.type = "button";
    toggleButton.className = "secondary-btn";
    toggleButton.textContent = "Change Password";
    toggleButton.id = "togglePasswordEditor";

    heading.appendChild(toggleButton);

    const actions = document.createElement("div");

    actions.className = "password-editor-actions";

    const cancelButton = document.createElement("button");

    cancelButton.type = "button";
    cancelButton.className = "secondary-btn";
    cancelButton.textContent = "Cancel";

    actions.appendChild(cancelButton);

    const submitButton = form.querySelector('button[type="submit"]');

    if (submitButton) {
      submitButton.textContent = "Update Password";
      submitButton.parentNode.insertBefore(actions, submitButton);

      actions.appendChild(submitButton);
    }

    function closeEditor() {
      form.reset();
      form.hidden = true;

      toggleButton.hidden = false;

      clearMessage("passwordSettingsMessage");
    }

    toggleButton.addEventListener("click", function () {
      form.hidden = false;
      toggleButton.hidden = true;

      $("currentPassword")?.focus();
    });

    cancelButton.addEventListener("click", closeEditor);
  }

  initializePasswordEditor();

  // ==========================================
  // CHANGE PASSWORD
  // ==========================================

  $("passwordSettingsForm")?.addEventListener("submit", async function (event) {
    event.preventDefault();

    clearMessage("passwordSettingsMessage");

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

    if (currentPassword === newPassword) {
      showMessage(
        "passwordSettingsMessage",
        "Your new password must be different.",
      );

      return;
    }

    const button = this.querySelector('button[type="submit"]');

    try {
      if (button) {
        button.disabled = true;
        button.textContent = "Updating...";
      }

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
      if (button) {
        button.disabled = !settingsIsAuthenticated();
        button.textContent = "Update Password";
      }
    }
  });

  // ==========================================
  // SUBSCRIPTION
  // ==========================================


  // =====================================================
  // BUDDIES SETTINGS INTELLIGENCE 1.0
  // =====================================================

  function getSettingsIntelligenceDisplay() {
    return window.BuddiesIntelligenceDisplay;
  }


  function getSettingsIntelligenceProfile() {

    if (!settingsIsAuthenticated()) {
      return null;
    }

    const engine = getSettingsFeatureAccess();

    const display = getSettingsIntelligenceDisplay();

    if (!engine || !display) {
      return null;
    }

    const plan = engine.getCurrentPlan();

    return {
      plan,
      tier: display.getTier(plan),
      capabilities: display.getCapabilities(plan),
    };
  }


  function setSettingsIntelligenceText(id, value) {

    const element = $(id);

    if (element) {
      element.textContent = String(value ?? "");
    }
  }


  function formatSettingsIntelligenceNumber(value) {

    if (
      value === null ||
      value === undefined ||
      value === ""
    ) {
      return "--";
    }

    const number = Number(value);

    return Number.isFinite(number) && number >= 0
      ? number.toLocaleString()
      : "--";
  }


  function clearSettingsIntelligence() {

    [
      "settingsIntelligenceBadge",
      "settingsIntelligenceCapabilities",
      "settingsIntelligenceComparison",
    ].forEach((id) => {
      $(id)?.replaceChildren();
    });

    [
      "settingsIntelligenceSection",
      "settingsIntelligenceUpgrade",
      "settingsIntelligencePremiumNotice",
    ].forEach((id) => {

      const element = $(id);

      if (element) {
        element.hidden = true;
      }
    });

    const section = $("settingsIntelligenceSection");

    if (section) {
      delete section.dataset.intelligencePlan;
    }

    setSettingsIntelligenceText(
      "settingsIntelligenceTitle",
      "Your Intelligence"
    );

    setSettingsIntelligenceText(
      "settingsResponseLimit",
      "--"
    );

    setSettingsIntelligenceText(
      "settingsIntelligenceUpgradeTitle",
      ""
    );

    setSettingsIntelligenceText(
      "settingsIntelligenceUpgradeText",
      ""
    );
  }


  function createSettingsComparisonCard(plan, currentPlan) {

    const display = getSettingsIntelligenceDisplay();

    if (!display) {
      return null;
    }

    const capabilities = display.getCapabilities(plan);

    const wrapper = document.createElement("div");

    wrapper.className =
      "settings-intelligence-comparison-item";

    wrapper.dataset.plan = plan;

    const isCurrent = plan === currentPlan;

    if (isCurrent) {
      wrapper.classList.add("current-plan");
      wrapper.setAttribute("aria-current", "true");
    }

    const status = document.createElement("span");

    status.className = "settings-intelligence-plan-status";

    status.textContent = isCurrent
      ? "Your current plan"
      : plan.charAt(0).toUpperCase() + plan.slice(1) + " plan";

    wrapper.appendChild(status);

    wrapper.appendChild(
      display.createCapabilityCard(plan)
    );

    const response = document.createElement("div");

    response.className = "settings-comparison-response";

    const label = document.createElement("span");

    label.textContent = "Maximum response tokens";

    const value = document.createElement("strong");

    value.textContent =
      formatSettingsIntelligenceNumber(
        capabilities.maxResponseTokens
      );

    response.append(label, value);

    wrapper.appendChild(response);

    return wrapper;
  }


  function renderSettingsIntelligenceComparison(currentPlan) {

    const container = $("settingsIntelligenceComparison");

    if (!container) return;

    container.replaceChildren();

    ["free", "standard", "premium"].forEach((plan) => {

      const card = createSettingsComparisonCard(
        plan,
        currentPlan
      );

      if (card) {
        container.appendChild(card);
      }
    });
  }


  function renderSettingsIntelligence() {

    const profile = getSettingsIntelligenceProfile();

    if (!profile) {
      clearSettingsIntelligence();
      return false;
    }

    const section = $("settingsIntelligenceSection");

    if (!section) {
      return false;
    }

    const display = getSettingsIntelligenceDisplay();

    const { plan, tier, capabilities } = profile;

    section.dataset.intelligencePlan = plan;

    setSettingsIntelligenceText(
      "settingsIntelligenceTitle",
      tier.name + " Intelligence"
    );

    display.renderBadge(
      $("settingsIntelligenceBadge"),
      {
        plan,
        compact: false,
        requireAuthentication: true,
      }
    );

    display.renderCapabilityCard(
      $("settingsIntelligenceCapabilities"),
      plan
    );

    setSettingsIntelligenceText(
      "settingsResponseLimit",
      formatSettingsIntelligenceNumber(
        capabilities.maxResponseTokens
      )
    );

    renderSettingsIntelligenceComparison(plan);

    const upgrade = $("settingsIntelligenceUpgrade");

    const premiumNotice = $("settingsIntelligencePremiumNotice");

    if (upgrade) {
      upgrade.hidden = plan === "premium";
    }

    if (premiumNotice) {
      premiumNotice.hidden = plan !== "premium";
    }

    if (plan === "free") {

      setSettingsIntelligenceText(
        "settingsIntelligenceUpgradeTitle",
        "Discover Advanced Intelligence"
      );

      setSettingsIntelligenceText(
        "settingsIntelligenceUpgradeText",
        "Explore Standard and Premium for expanded expertise, " +
        "conversation context and memory retrieval."
      );

    } else if (plan === "standard") {

      setSettingsIntelligenceText(
        "settingsIntelligenceUpgradeTitle",
        "Discover Expert Intelligence"
      );

      setSettingsIntelligenceText(
        "settingsIntelligenceUpgradeText",
        "Explore Premium for our highest companion " +
        "intelligence configuration."
      );

    } else {

      setSettingsIntelligenceText(
        "settingsIntelligenceUpgradeTitle",
        ""
      );

      setSettingsIntelligenceText(
        "settingsIntelligenceUpgradeText",
        ""
      );
    }

    section.hidden = false;

    return true;
  }


  window.BuddiesSettingsIntelligence = Object.freeze({
    getProfile: getSettingsIntelligenceProfile,
    render: renderSettingsIntelligence,
    clear: clearSettingsIntelligence,
    refresh: renderSettingsIntelligence,
  });


  function populateSubscriptionSettings() {

    if (!settingsIsAuthenticated()) {
      clearSettingsIntelligence();
      return;
    }

    renderSettingsIntelligence();

    const user = currentSettingsUser;
    const engine = getSettingsFeatureAccess();

    const state = engine.getState();
    const effectivePlan = engine.getCurrentPlan();

    if ($("settingsPlan")) {
      $("settingsPlan").textContent =
        state.planName || effectivePlan;
    }

    if ($("settingsSubscriptionStatus")) {
      const expired =
        user.plan !== "free" &&
        effectivePlan === "free" &&
        user.subscriptionExpiresAt &&
        Date.parse(user.subscriptionExpiresAt) <= Date.now();

      $("settingsSubscriptionStatus").textContent =
        expired
          ? "Expired"
          : formatStatus(user.subscriptionStatus);
    }

    if ($("settingsSubscriptionExpiry")) {
      const expiry = user.subscriptionExpiresAt;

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
    }

    if ($("settingsCancellationNotice")) {
      const status = user.subscriptionStatus;

      if (status === "cancelled" && effectivePlan !== "free") {
        $("settingsCancellationNotice").textContent =
          "Your subscription has been cancelled. Your access remains available until its expiry date.";
      } else if (effectivePlan === "free") {
        $("settingsCancellationNotice").textContent =
          "You're currently using the Free plan. Explore other plans to unlock additional features.";
      } else {
        $("settingsCancellationNotice").textContent =
          "Your subscription information is up to date.";
      }
    }
  }

  function formatStatus(status) {
    if (!status) return "Free";

    return status.charAt(0).toUpperCase() + status.slice(1);
  }

  // ==========================================
  // MEMORY MANAGEMENT
  // ==========================================

  async function loadMemories() {
    const version = ++memoryRequestVersion;

    if (!settingsIsAuthenticated()) return;

    const list = $("settingsMemoryList");

    if (!list) return;

    list.replaceChildren();

    const loading = document.createElement("p");

    loading.textContent = "Loading your memories...";

    list.appendChild(loading);

    try {
      const requestedUser = currentSettingsUser?.id;

      const data = await apiRequest("memories/");

      if (
        !settingsIsAuthenticated() ||
        currentSettingsUser.id !== requestedUser ||
        version !== memoryRequestVersion
      ) {
        return;
      }

      list.replaceChildren();

      const memories = data.memories || [];

      if (memories.length === 0) {
        const empty = document.createElement("p");

        empty.className = "empty-memory-message";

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
      if (
        !settingsIsAuthenticated() ||
        version !== memoryRequestVersion
      ) {
        return;
      }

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
      button.disabled = !settingsIsAuthenticated();

      showMessage("memorySettingsMessage", error.message);
    }
  }

  $("refreshMemoriesBtn")?.addEventListener("click", async function () {
    this.disabled = true;

    await loadMemories();

    this.disabled = !settingsIsAuthenticated();
  });

  // ==========================================
  // CLEAR ALL MEMORIES
  // ==========================================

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
      this.textContent = "Clearing...";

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
      this.disabled = !settingsIsAuthenticated();
      this.textContent = "Clear All Memories";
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
      this.textContent = "Logging out...";

      await apiRequest("logout/", "POST", {});

      handleSettingsAuthenticationFailure();

      sessionStorage.clear();

      window.location.href = "../index.html";
    } catch (error) {
      this.disabled = !settingsIsAuthenticated();
      this.textContent = "Log Out";

      alert(error.message);
    }
  });

  // =====================================================
  // CENTRAL SUBSCRIPTION SYNCHRONIZATION
  // =====================================================

  window.addEventListener(
    "buddies:dashboard-loaded",
    () => {
      synchronizeSettingsUser();
    }
  );

  window.addEventListener(
    "buddies:subscription-changed",
    () => {
      if (!getSettingsFeatureAccess()?.isInitialized()) {
        clearSettingsSubscription();
        return;
      }

      if (settingsIsAuthenticated()) {
        populateSubscriptionSettings();
        updateSettingsControls();
      }
    }
  );

  window.BuddiesDashboardSettings = Object.freeze({
    refresh: loadSettings,
    isAuthenticated: settingsIsAuthenticated,
    synchronize: synchronizeSettingsUser,
    clear: clearSettingsSubscription,
  });

  if (
    typeof currentUser !== "undefined" &&
    currentUser &&
    getSettingsFeatureAccess()?.isInitialized()
  ) {
    synchronizeSettingsUser();
  } else {
    clearSettingsIntelligence();
    updateSettingsControls();
  }

  console.info(
    "Buddies Dashboard Settings 2.0 loaded."
  );

})();

