// ==========================================
// BUDDIES DASHBOARD
// COMPANION MANAGEMENT CENTRE
// ==========================================

const API_URL =
  ["localhost", "127.0.0.1"].includes(window.location.hostname)
    ? "http://127.0.0.1:8000/api/accounts/"
    : "https://buddies-6c8q.onrender.com/api/accounts/";

let currentUser = null;
let companionModalMode = "add";
let companionBeingReplaced = null;
let csrfToken = null;

// =====================================================
// BUDDIES DASHBOARD SUBSCRIPTION INTEGRATION 1.0
// =====================================================

// BUDDIES DASHBOARD AUTH HARDENING 1.0

let dashboardLoading = false;
let dashboardPendingRequest = null;
let dashboardAuthVersion = 0;
let dashboardExpiryTimer = null;
let dashboardSessionInvalidated = false;

function getDashboardAuthVersion() {
  return dashboardAuthVersion;
}

function assertDashboardSession(version) {
  if (
    version !== dashboardAuthVersion ||
    !dashboardIsAuthenticated()
  ) {
    throw new Error("Your account session has changed.");
  }
}

function scheduleDashboardExpiryCheck() {
  clearTimeout(dashboardExpiryTimer);

  if (!dashboardIsAuthenticated()) return;

  const engine = getDashboardFeatureAccess();

  if (engine.getCurrentPlan() === "free") return;

  const expiry = Date.parse(
    currentUser.subscriptionExpiresAt
  );

  if (!Number.isFinite(expiry)) return;

  const delay = Math.max(
    0,
    Math.min(expiry - Date.now() + 100, 2147483647)
  );

  dashboardExpiryTimer = setTimeout(() => {
    if (!dashboardIsAuthenticated()) return;

    updatePlanUI(currentUser);
    updateMessageUsage(currentUser);
    updateCompanionInterface(currentUser);
    updateDashboardControls();

    window.BuddiesDashboardSettings?.synchronize();

    loadDashboard();
  }, delay);
}


function getDashboardFeatureAccess() {
  const engine = window.BuddiesFeatureAccess;

  if (!engine) {
    throw new Error("Buddies Feature Access Engine is unavailable.");
  }

  return engine;
}

function dashboardIsAuthenticated() {
  return Boolean(
    currentUser &&
    window.BuddiesFeatureAccess?.isInitialized()
  );
}

function setDashboardText(id, value) {
  const element = document.getElementById(id);

  if (element) {
    element.textContent = String(value);
  }
}

function clearDashboardSubscription() {
  dashboardAuthVersion++;
  dashboardSessionInvalidated = true;

  clearTimeout(dashboardExpiryTimer);

  dashboardExpiryTimer = null;
  dashboardPendingRequest = null;

  currentUser = null;
  csrfToken = null;

  window.BuddiesFeatureAccess?.reset();

  clearDashboardIntelligence();

  const storageKeys = [
    "buddiesPlan",
    "userPlan",
    "selectedCompanions",
    "activeCompanion",
    "companionCustomName",
    "companionPersonality",
    "communicationStyle",
    "customInstructions",
    "messagesRemaining",
    "dailyMessageLimit",
    "email",
    "firstName",
    "lastName",
    "buddiesStartNewConversation",
  ];

  storageKeys.forEach((key) => {
    sessionStorage.removeItem(key);
  });

  closeAllModals();

  if (customCompanionName) {
    customCompanionName.value = "";
  }

  if (customInstructions) {
    customInstructions.value = "";
  }

  if (customizeCompanionType) {
    customizeCompanionType.value = "";
  }

  if (customCommunication) {
    customCommunication.value = "";
  }

  if (customPersonality) {
    Array.from(customPersonality.options).forEach(
      (option) => {
        option.selected = false;
      }
    );
  }

  setDashboardText("userName", "there");
  setDashboardText("sidebarPlan", "NOT SIGNED IN");
  setDashboardText("companionCount", "--");
  setDashboardText("replacementCount", "--");
  setDashboardText("companionName", "No active companion");
  setDashboardText("companionType", "");
  setDashboardText("personality", "Sign in to access your companions.");

  document.querySelectorAll(".plan-badge").forEach((badge) => {
    badge.textContent = "NOT SIGNED IN";
  });

  if (characterImage) {
    characterImage.style.display = "none";
    characterImage.removeAttribute("src");
  }

  if (companionGrid) {
    companionGrid.innerHTML =
      '<div class="companion-empty">Sign in to view your companions.</div>';
  }

  const usageContainer = document.getElementById("usageContainer");

  if (usageContainer) {
    usageContainer.style.display = "none";
  }

  const recentChats = document.getElementById("recentChats");

  if (recentChats) {
    recentChats.textContent = "Sign in to view your conversations.";
  }

  updateDashboardControls();
}

function initializeDashboardSubscription(response) {
  const engine = getDashboardFeatureAccess();

  if (
    !response ||
    response.success === false ||
    !response.user?.id
  ) {
    clearDashboardSubscription();

    throw new Error("Unable to identify your account.");
  }

  currentUser = response.user;

  if (!engine.initialize(response)) {
    clearDashboardSubscription();

    throw new Error("Unable to initialize subscription information.");
  }

  return currentUser;
}

function validateDashboardCompanion(companion) {
  if (!dashboardIsAuthenticated()) {
    alert("Please sign in to continue.");
    return false;
  }

  if (!getDashboardFeatureAccess().canAccessCompanion(companion)) {
    alert("This companion is unavailable under your current plan.");
    return false;
  }

  return true;
}

function validateDashboardAdd() {
  if (!dashboardIsAuthenticated()) {
    alert("Please sign in to continue.");
    return false;
  }

  if (!getDashboardFeatureAccess().canAddCompanion()) {
    alert("Your current subscription does not allow another companion.");
    return false;
  }

  return true;
}

function validateDashboardReplacement(companion) {
  if (!validateDashboardCompanion(companion)) {
    return false;
  }

  if (!getDashboardFeatureAccess().canReplaceCompanion()) {
    alert("No companion replacements are available under your current plan.");
    return false;
  }

  return true;
}

function updateDashboardControls() {
  const engine = window.BuddiesFeatureAccess;
  const authenticated = dashboardIsAuthenticated();

  const activeAvailable = Boolean(
    authenticated &&
    engine.canAccessCompanion(currentUser.activeCompanion)
  );

  const canAdd = Boolean(
    authenticated &&
    engine.canAddCompanion()
  );

  if (addCompanionBtn) {
    addCompanionBtn.disabled = !canAdd;
  }

  ["startChatBtn", "activeCustomizeBtn", "newChatBtn"].forEach((id) => {
    const button = document.getElementById(id);

    if (button) {
      button.disabled = !activeAvailable;
    }
  });
}

function getDashboardSubscriptionState() {
  return getDashboardFeatureAccess().getState();
}


// ==========================================
// COMPANION IMAGES
// ==========================================

const companionImages = {
  "Male Friend": "male-friend.jpg",
  "Female Friend": "female-friend.jpg",
  "Mother Figure": "mother.jpg",
  "Father Figure": "father.jpg",
  Guardian: "guardian.png",
  Grandparent: "grandparent.jpg",
  "Financial Coach": "financial.jpg",
  Motivator: "motivator.jpg",
  "AI Assistant": "ai-robot.png",
  "Custom AI": "custom-ai.png",
};

// Corrected folder path
const IMAGE_PATH = "../SIGN  UP 3/Img/";

// ==========================================
// HTML ELEMENTS
// ==========================================

const userName = document.getElementById("userName");

const companionNameElement = document.getElementById("companionName");
const companionTypeElement = document.getElementById("companionType");
const personalityElement = document.getElementById("personality");
const characterImage = document.getElementById("companionImage");

const companionGrid = document.getElementById("companionGrid");

const companionCount = document.getElementById("companionCount");
const replacementCount = document.getElementById("replacementCount");

const companionPlanNotice = document.getElementById("companionPlanNotice");

const addCompanionBtn = document.getElementById("addCompanionBtn");
const addCompanionModal = document.getElementById("addCompanionModal");
const newCompanionSelect = document.getElementById("newCompanionSelect");
const confirmAddCompanion = document.getElementById("confirmAddCompanion");

const customizeCompanionModal = document.getElementById(
  "customizeCompanionModal",
);

const customizeCompanionType = document.getElementById(
  "customizeCompanionType",
);

const customCompanionName = document.getElementById("customCompanionName");
const customPersonality = document.getElementById("customPersonality");
const customCommunication = document.getElementById("customCommunication");
const customInstructions = document.getElementById("customInstructions");

const saveCompanionCustomization = document.getElementById(
  "saveCompanionCustomization",
);

// ==========================================
// SAFE HTML
// ==========================================

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => {
    const entities = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;",
    };

    return entities[character];
  });
}

// ==========================================
// CSRF TOKEN
// ==========================================

async function ensureCSRFToken() {
  const version = getDashboardAuthVersion();

  assertDashboardSession(version);

  try {
    const response = await fetch(`${API_URL}csrf/`, {
      method: "GET",
      credentials: "include",
      cache: "no-store",
    });

    if (response.status === 401) {
      clearDashboardSubscription();
      throw new Error("Your login session has expired.");
    }

    if (!response.ok) {
      throw new Error(`CSRF request failed: ${response.status}`);
    }

    const result = await response.json();

    if (!result.success || !result.csrfToken) {
      throw new Error("The server did not provide a CSRF token.");
    }

    assertDashboardSession(version);

    csrfToken = result.csrfToken;

    return csrfToken;
  } catch (error) {
    console.error("CSRF ERROR:", error);
    throw new Error("Could not obtain security token. Please refresh.");
  }
}

// ==========================================
// API REQUESTS
// ==========================================

async function apiPost(endpoint, payload) {
  const version = getDashboardAuthVersion();

  assertDashboardSession(version);

  const token = await ensureCSRFToken();

  assertDashboardSession(version);

  const response = await fetch(`${API_URL}${endpoint}`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token,
    },
    body: JSON.stringify(payload),
  });

  assertDashboardSession(version);

  if (response.status === 401) {
    clearDashboardSubscription();
    throw new Error("Your login session has expired. Please log in again.");
  }

  let result;

  try {
    result = await response.json();
  } catch {
    throw new Error("The server returned an invalid response.");
  }

  assertDashboardSession(version);

  if (!response.ok || !result.success) {
    throw new Error(result.message || "The request could not be completed.");
  }

  return result;
}

// ==========================================
// PLAN DISPLAY
// ==========================================

function updatePlanUI(user) {
  const engine = getDashboardFeatureAccess();

  const plan = engine.getCurrentPlan();
  const state = engine.getState();

  const planName =
    `${String(state.planName || plan).toUpperCase()} PLAN`;

  document.querySelectorAll(".plan-badge").forEach((badge) => {
    badge.textContent = planName;
  });

  setDashboardText("sidebarPlan", planName);

  sessionStorage.setItem("buddiesPlan", plan);
}

// ==========================================
// DAILY MESSAGE USAGE
// ==========================================

function updateMessageUsage(user) {
  const engine = getDashboardFeatureAccess();

  const container = document.getElementById("usageContainer");
  const usageText = document.getElementById("messageUsage");
  const usageBar = document.getElementById("usageBar");

  if (!container || !usageText || !usageBar) return;

  const allowance = engine.getMessageAllowance();

  container.style.display = "block";

  const limit = Number(allowance.limit);
  const used = Number(allowance.used);
  const remaining = Number(allowance.remaining);

  if (
    !Number.isFinite(limit) ||
    !Number.isFinite(used) ||
    !Number.isFinite(remaining) ||
    limit < 0 ||
    used < 0 ||
    remaining < 0
  ) {
    usageText.textContent = "Unable to display message allowance.";
    usageBar.style.width = "0%";
    return;
  }

  usageText.textContent =
    `${remaining} of ${limit} messages remaining today`;

  const percentage = limit > 0
    ? Math.min(100, (used / limit) * 100)
    : 0;

  usageBar.style.width = `${percentage}%`;

  sessionStorage.setItem("messagesRemaining", String(remaining));
  sessionStorage.setItem("dailyMessageLimit", String(limit));
}

// ==========================================
// COMPANION SETTINGS
// ==========================================

function getCompanionSettings(user, companion) {
  const settings = user.companionSettings || {};

  return (
    settings[companion] || {
      name: companion,
      personality: [],
      communicationStyle: "",
      customInstructions: "",
    }
  );
}

function getCompanionDisplayName(user, companion) {
  const settings = getCompanionSettings(user, companion);
  return settings.name || companion;
}

// ==========================================
// SESSION STORAGE
// ==========================================

function saveCompanionSession(user) {
  const selected = user.selectedCompanions || [];
  const active = user.activeCompanion || selected[0] || "";

  const settings = getCompanionSettings(user, active);

  sessionStorage.setItem("selectedCompanions", JSON.stringify(selected));
  sessionStorage.setItem("activeCompanion", active);

  sessionStorage.setItem("companionCustomName", settings.name || active);

  sessionStorage.setItem(
    "companionPersonality",
    JSON.stringify(settings.personality || []),
  );

  sessionStorage.setItem(
    "communicationStyle",
    settings.communicationStyle || "",
  );

  sessionStorage.setItem(
    "customInstructions",
    settings.customInstructions || "",
  );

  sessionStorage.setItem("email", user.email || "");
}

// ==========================================
// ACTIVE COMPANION DISPLAY
// ==========================================


// =====================================================
// BUDDIES DASHBOARD INTELLIGENCE 1.0
// =====================================================

const DASHBOARD_INTELLIGENCE_THEMES = Object.freeze({
  free: Object.freeze({
    name: "Essential Intelligence",
    shortName: "Essential",
    symbol: "\u2726",
    description:
      "Everyday conversations, foundational expertise and personalized support.",
    upgrade:
      "Explore Standard for Advanced Intelligence, specialized expertise and expanded context."
  }),

  standard: Object.freeze({
    name: "Advanced Intelligence",
    shortName: "Advanced",
    symbol: "\u2726\u2726",
    description:
      "Specialized expertise, enhanced personalization and expanded conversation context.",
    upgrade:
      "Explore Premium for Expert Intelligence, advanced expertise and deeper personalization."
  }),

  premium: Object.freeze({
    name: "Expert Intelligence",
    shortName: "Expert",
    symbol: "\u2726\u2726\u2726",
    description:
      "Advanced expertise, deeper personalization and the largest available context allowance.",
    upgrade: ""
  })
});


function getDashboardIntelligenceProfile() {
  if (!dashboardIsAuthenticated()) {
    return null;
  }

  const engine = getDashboardFeatureAccess();

  const requestedPlan = engine.getCurrentPlan();

  const plan = Object.prototype.hasOwnProperty.call(
    DASHBOARD_INTELLIGENCE_THEMES,
    requestedPlan
  )
    ? requestedPlan
    : "free";

  const capabilities =
    engine.getIntelligenceCapabilities() || {};

  return {
    plan,
    theme: DASHBOARD_INTELLIGENCE_THEMES[plan],
    capabilities
  };
}


function createDashboardIntelligenceBadge(
  compact = false,
  locked = false
) {
  if (!dashboardIsAuthenticated()) {
    return "";
  }

  if (locked) {
    return `
      <span class="dashboard-intelligence-badge intelligence-locked">
        <span aria-hidden="true">&#128274;</span>
        <span>Companion Locked</span>
      </span>
    `;
  }

  const profile = getDashboardIntelligenceProfile();

  if (!profile) {
    return "";
  }

  const { plan, theme } = profile;

  const label = compact
    ? theme.shortName
    : theme.name;

  return `
    <span
      class="dashboard-intelligence-badge intelligence-${plan}
        ${compact ? "intelligence-compact" : ""}"
      aria-label="${escapeHTML(theme.name)}"
    >
      <span class="intelligence-symbol" aria-hidden="true">
        ${escapeHTML(theme.symbol)}
      </span>

      <span>${escapeHTML(label)}</span>
    </span>
  `;
}


function formatDashboardIntelligenceValue(value) {
  if (value === null || value === undefined || value === "") {
    return "--";
  }

  const number = Number(value);

  if (!Number.isFinite(number) || number < 0) {
    return "--";
  }

  return number.toLocaleString();
}


function clearDashboardIntelligence() {
  [
    "activeIntelligenceBadge",
    "dashboardIntelligenceBadge"
  ].forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.replaceChildren();
    }
  });

  [
    "activeIntelligenceBadge",
    "dashboardIntelligenceOverview",
    "dashboardIntelligenceUpgrade"
  ].forEach((id) => {
    const element = document.getElementById(id);

    if (element) {
      element.hidden = true;
    }
  });

  [
    "dashboardExpertiseLevel",
    "dashboardMemoryLimit",
    "dashboardHistoryLimit",
    "dashboardResponseLimit"
  ].forEach((id) => {
    setDashboardText(id, "--");
  });

  setDashboardText("dashboardIntelligenceDescription", "");
  setDashboardText("dashboardIntelligenceUpgradeText", "");
  setDashboardText(
    "dashboardIntelligenceTitle",
    "Your Intelligence Level"
  );

  document.querySelectorAll(
    ".companion-card .dashboard-intelligence-badge"
  ).forEach((badge) => badge.remove());
}


function renderDashboardIntelligence() {
  const profile = getDashboardIntelligenceProfile();

  if (!profile) {
    clearDashboardIntelligence();
    return;
  }

  const { plan, theme, capabilities } = profile;

  const engine = getDashboardFeatureAccess();

  const overview = document.getElementById(
    "dashboardIntelligenceOverview"
  );

  const activeBadge = document.getElementById(
    "activeIntelligenceBadge"
  );

  const overviewBadge = document.getElementById(
    "dashboardIntelligenceBadge"
  );

  const upgradeNotice = document.getElementById(
    "dashboardIntelligenceUpgrade"
  );

  if (overview) {
    overview.hidden = false;
    overview.dataset.intelligencePlan = plan;
  }

  if (overviewBadge) {
    overviewBadge.innerHTML =
      createDashboardIntelligenceBadge();
  }

  if (activeBadge) {
    const accessible = engine.canAccessCompanion(
      currentUser.activeCompanion
    );

    activeBadge.hidden = !accessible;

    activeBadge.innerHTML = accessible
      ? createDashboardIntelligenceBadge()
      : "";
  }

  setDashboardText(
    "dashboardIntelligenceTitle",
    theme.name
  );

  setDashboardText(
    "dashboardIntelligenceDescription",
    theme.description
  );

  const expertise = String(
    capabilities.expertiseLevel ||
    engine.getExpertiseLevel() ||
    ""
  );

  setDashboardText(
    "dashboardExpertiseLevel",
    expertise
      ? expertise.charAt(0).toUpperCase() + expertise.slice(1)
      : "--"
  );

  setDashboardText(
    "dashboardMemoryLimit",
    formatDashboardIntelligenceValue(
      capabilities.memoryLimit
    )
  );

  setDashboardText(
    "dashboardHistoryLimit",
    formatDashboardIntelligenceValue(
      capabilities.historyLimit
    )
  );

  setDashboardText(
    "dashboardResponseLimit",
    formatDashboardIntelligenceValue(
      capabilities.maxResponseTokens
    )
  );

  if (upgradeNotice) {
    upgradeNotice.hidden = plan === "premium";
  }

  setDashboardText(
    "dashboardIntelligenceUpgradeText",
    theme.upgrade
  );
}


window.BuddiesDashboardIntelligence = Object.freeze({
  getProfile: getDashboardIntelligenceProfile,
  createBadge: createDashboardIntelligenceBadge,
  render: renderDashboardIntelligence,
  clear: clearDashboardIntelligence
});


function renderActiveCompanion(user) {
  const engine = getDashboardFeatureAccess();

  const active = engine.canAccessCompanion(user.activeCompanion)
    ? user.activeCompanion
    : null;

  if (!active) {
    if (companionNameElement) {
      companionNameElement.textContent = "No companion selected";
    }

    if (companionTypeElement) {
      companionTypeElement.textContent = "";
    }

    if (personalityElement) {
      personalityElement.textContent = "Choose a companion to get started.";
    }

    if (characterImage) {
      characterImage.style.display = "none";
      characterImage.removeAttribute("src");
    }

    return;
  }

  const settings = getCompanionSettings(user, active);

  if (companionNameElement) {
    companionNameElement.textContent = settings.name || active;
  }

  if (companionTypeElement) {
    companionTypeElement.textContent = active;
  }

  if (personalityElement) {
    const personality = Array.isArray(settings.personality)
      ? settings.personality
      : [];

    personalityElement.textContent = personality.length
      ? `Personality: ${personality.join(", ")}`
      : "Your companion is ready to connect with you.";
  }

  if (characterImage) {
    const image = companionImages[active];

    if (image) {
      characterImage.src = IMAGE_PATH + image;
      characterImage.alt = settings.name || active;
      characterImage.style.display = "block";

      characterImage.onerror = function () {
        this.style.display = "none";
      };
    } else {
      characterImage.style.display = "none";
    }
  }
}

// ==========================================
// COMPANION PLAN INFORMATION
// ==========================================

function renderCompanionPlanInfo(user) {
  const engine = getDashboardFeatureAccess();

  const plan = engine.getCurrentPlan();
  const accessible = engine.getAccessibleCompanions();
  const locked = engine.getLockedCompanions();

  const limit = engine.getCompanionLimit();
  const replacements = engine.getReplacementAllowance();

  if (companionCount) {
    companionCount.textContent =
      `${accessible.length} / ${limit}` +
      (locked.length ? ` (${locked.length} locked)` : "");
  }

  if (replacementCount) {
    if (replacements.unlimited) {
      replacementCount.textContent = "Unlimited";
    } else if (!replacements.limit) {
      replacementCount.textContent = "Not included";
    } else {
      replacementCount.textContent =
        `${replacements.remaining} of ${replacements.limit} left`;
    }
  }

  if (companionPlanNotice) {
    companionPlanNotice.style.display =
      plan === "premium" ? "none" : "flex";

    const title = companionPlanNotice.querySelector("h3");
    const description = companionPlanNotice.querySelector("p");

    if (plan === "free") {
      if (title) {
        title.textContent = "Unlock more companions";
      }

      if (description) {
        description.textContent =
          "Standard includes up to 3 companions and Advanced intelligence.";
      }
    }

    if (plan === "standard") {
      if (title) {
        title.textContent = "Explore Premium";
      }

      if (description) {
        description.textContent =
          "Premium includes up to 10 companions, Expert intelligence and unlimited replacements.";
      }
    }
  }

  updateDashboardControls();
}

// ==========================================
// COMPANION CARD RENDERING
// ==========================================

function renderCompanions(user) {
  if (!companionGrid) return;

  const engine = getDashboardFeatureAccess();

  const selected = engine.getSelectedCompanions();
  const active = user.activeCompanion || "";

  const canReplace = engine.canReplaceCompanion();
  const canRemove = canReplace && engine.hasPaidSubscription();

  if (selected.length === 0) {
    companionGrid.innerHTML = `
      <div class="companion-empty">
        <h3>No companions selected</h3>
        <p>Choose a companion to get started.</p>
      </div>
    `;

    return;
  }

  companionGrid.innerHTML = selected
    .map((companion) => {
      const settings = getCompanionSettings(user, companion);
      const name = settings.name || companion;
      const image = companionImages[companion];
      const isLocked = !engine.canAccessCompanion(companion);
      const isActive = companion === active && !isLocked;

      const canSwitch = !isLocked &&
        engine.canSwitchCompanion(companion);

      const personality = Array.isArray(settings.personality)
        ? settings.personality.join(", ")
        : "";

      return `
        <div class="companion-card ${isActive ? "active" : ""} ${isLocked ? "locked" : ""}">

          ${
            isActive
              ? `<span class="card-active-badge">ACTIVE COMPANION</span>`
              : ""
          }

          <div class="card-companion-image">
            ${
              image
                ? `<img src="${IMAGE_PATH}${image}" alt="${escapeHTML(name)}"
                    onerror="this.style.display='none'">`
                : ""
            }
          </div>

          <h3>${escapeHTML(name)}</h3>

          <p class="card-companion-type">
            ${escapeHTML(companion)}
          </p>

          <div class="card-intelligence-slot">
            ${createDashboardIntelligenceBadge(true, isLocked)}
          </div>

          <p class="card-personality">
            ${
              personality
                ? escapeHTML(personality)
                : "Personality not customized yet."
            }
          </p>

          ${isLocked ? `
            <p class="card-personality">
              Locked under your current subscription.
              Your companion settings are preserved.
            </p>
          ` : ""}

          <div class="card-actions">

            ${
              !isActive && canSwitch
                ? `
                  <button
                    class="switch-companion-btn"
                    data-action="switch"
                    data-companion="${escapeHTML(companion)}">
                    Switch
                  </button>
                `
                : ""
            }

            ${
              isLocked
                ? `<button
                     class="switch-companion-btn"
                     data-action="upgrade">
                     Explore Plans
                   </button>`
                : `<button
                     class="customize-companion-btn"
                     data-action="customize"
                     data-companion="${escapeHTML(companion)}">
                     Customize
                   </button>`
            }

            ${
              canReplace && !isLocked
                ? `
                  <button
                    class="replace-companion-btn"
                    data-action="replace"
                    data-companion="${escapeHTML(companion)}">
                    Replace
                  </button>
                `
                : ""
            }

            ${
              canRemove && !isLocked
                ? `
                  <button
                    class="remove-companion-btn"
                    data-action="remove"
                    data-companion="${escapeHTML(companion)}">
                    Remove
                  </button>
                `
                : ""
            }

          </div>
        </div>
      `;
    })
    .join("");
}

// ==========================================
// REFRESH COMPANION INFORMATION
// ==========================================

function updateCompanionInterface(user) {
  renderActiveCompanion(user);
  renderCompanions(user);
  renderCompanionPlanInfo(user);
  renderDashboardIntelligence();
  saveCompanionSession(user);
}

// ==========================================
// MODAL HELPERS
// ==========================================

function openModal(modal) {
  modal?.classList.add("show");
}

function closeModal(modal) {
  modal?.classList.remove("show");
}

function closeAllModals() {
  closeModal(addCompanionModal);
  closeModal(customizeCompanionModal);
}

// ==========================================
// ADD COMPANION MODAL
// ==========================================

function openAddCompanionModal() {
  if (!newCompanionSelect || !validateDashboardAdd()) return;

  companionModalMode = "add";
  companionBeingReplaced = null;

  const selected = currentUser.selectedCompanions || [];

  const available =
    currentUser.availableCompanions || Object.keys(companionImages);

  const unselected = available.filter(
    (companion) => !selected.includes(companion),
  );

  if (unselected.length === 0) {
    alert("You have already selected all available companions.");
    return;
  }

  newCompanionSelect.innerHTML = unselected
    .map(
      (companion) => `
        <option value="${escapeHTML(companion)}">
          ${escapeHTML(companion)}
        </option>
      `,
    )
    .join("");

  const heading = addCompanionModal?.querySelector("h2");
  const description = addCompanionModal?.querySelector(".modal-description");

  if (heading) heading.textContent = "Add a Companion";

  if (description) {
    description.textContent =
      "Choose another companion to add to your account.";
  }

  if (confirmAddCompanion) {
    confirmAddCompanion.textContent = "Add Companion";
  }

  openModal(addCompanionModal);
}

// ==========================================
// REPLACE COMPANION MODAL
// ==========================================

function openReplaceCompanionModal(oldCompanion) {
  if (
    !newCompanionSelect ||
    !validateDashboardReplacement(oldCompanion)
  ) return;

  const selected = currentUser.selectedCompanions || [];

  const available =
    currentUser.availableCompanions || Object.keys(companionImages);

  const unselected = available.filter(
    (companion) => !selected.includes(companion),
  );

  if (unselected.length === 0) {
    alert("There are no other companions available to replace with.");
    return;
  }

  companionModalMode = "replace";
  companionBeingReplaced = oldCompanion;

  newCompanionSelect.innerHTML = unselected
    .map(
      (companion) => `
        <option value="${escapeHTML(companion)}">
          ${escapeHTML(companion)}
        </option>
      `,
    )
    .join("");

  const heading = addCompanionModal?.querySelector("h2");
  const description = addCompanionModal?.querySelector(".modal-description");

  if (heading) heading.textContent = "Replace Companion";

  if (description) {
    description.textContent = `Choose a new companion to replace ${oldCompanion}.`;
  }

  if (confirmAddCompanion) {
    confirmAddCompanion.textContent = "Replace Companion";
  }

  openModal(addCompanionModal);
}

// ==========================================
// CONFIRM ADD OR REPLACE
// ==========================================

confirmAddCompanion?.addEventListener("click", async () => {
  const newCompanion = newCompanionSelect?.value;

  if (!newCompanion) {
    alert("Please select a companion.");
    return;
  }

  if (companionModalMode === "replace") {
    if (!validateDashboardReplacement(companionBeingReplaced)) return;
  } else {
    if (!validateDashboardAdd()) return;
  }

  confirmAddCompanion.disabled = true;

  try {
    let result;

    if (companionModalMode === "replace") {
      result = await apiPost("companions/replace/", {
        oldCompanion: companionBeingReplaced,
        newCompanion,
      });
    } else {
      result = await apiPost("companions/add/", {
        companion: newCompanion,
      });
    }

    closeModal(addCompanionModal);

    alert(result.message || "Companion updated successfully.");

    await loadDashboard();
  } catch (error) {
    console.error("COMPANION ACTION ERROR:", error);
    alert(error.message);
  } finally {
    confirmAddCompanion.disabled = !dashboardIsAuthenticated();
  }
});

// ==========================================
// CUSTOMIZE COMPANION
// ==========================================

function openCustomizeModal(companion) {
  if (!validateDashboardCompanion(companion)) return;

  const settings = getCompanionSettings(currentUser, companion);

  if (customizeCompanionType) {
    customizeCompanionType.value = companion;
  }

  if (customCompanionName) {
    customCompanionName.value = settings.name || companion;
  }

  if (customPersonality) {
    const selected = Array.isArray(settings.personality)
      ? settings.personality
      : [];

    Array.from(customPersonality.options).forEach((option) => {
      option.selected = selected.includes(option.value);
    });
  }

  if (customCommunication) {
    customCommunication.value = settings.communicationStyle || "";
  }

  if (customInstructions) {
    customInstructions.value = settings.customInstructions || "";
  }

  openModal(customizeCompanionModal);
}

// ==========================================
// SAVE COMPANION CUSTOMIZATION
// ==========================================

saveCompanionCustomization?.addEventListener("click", async () => {
  const companion = customizeCompanionType?.value;

  if (!companion) {
    alert("Could not identify this companion.");
    return;
  }

  const personality = customPersonality
    ? Array.from(customPersonality.selectedOptions).map(
        (option) => option.value,
      )
    : [];

  const payload = {
    companion,
    name: customCompanionName?.value.trim() || companion,
    personality,
    communicationStyle: customCommunication?.value || "",
    customInstructions: customInstructions?.value.trim() || "",
  };

  if (!validateDashboardCompanion(companion)) return;

  saveCompanionCustomization.disabled = true;

  try {
    const result = await apiPost("companions/settings/", payload);

    closeModal(customizeCompanionModal);

    alert(result.message || "Companion customization saved.");

    await loadDashboard();
  } catch (error) {
    console.error("CUSTOMIZATION ERROR:", error);
    alert(error.message);
  } finally {
    saveCompanionCustomization.disabled = !dashboardIsAuthenticated();
  }
});

// ==========================================
// COMPANION CARD ACTIONS
// ==========================================

companionGrid?.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");

  if (!button || !currentUser) return;

  const action = button.dataset.action;
  const companion = button.dataset.companion;

  if (action === "upgrade") {
    goToUpgradePage();
    return;
  }

  if (!companion || !validateDashboardCompanion(companion)) return;

  if (
    ["replace", "remove"].includes(action) &&
    !validateDashboardReplacement(companion)
  ) return;

  if (
    action === "switch" &&
    !getDashboardFeatureAccess().canSwitchCompanion(companion)
  ) return;

  if (action === "customize") {
    openCustomizeModal(companion);
    return;
  }

  if (action === "replace") {
    openReplaceCompanionModal(companion);
    return;
  }

  if (action === "switch") {
    button.disabled = true;

    try {
      const result = await apiPost("companions/switch/", {
        companion,
      });

      alert(result.message || "Active companion changed.");

      await loadDashboard();
    } catch (error) {
      alert(error.message);
    } finally {
      button.disabled = !dashboardIsAuthenticated();
    }

    return;
  }

  if (action === "remove") {
    const confirmed = confirm(
      `Are you sure you want to remove ${companion}?\n\nThis action may use one of your monthly replacements.`,
    );

    if (!confirmed) return;

    button.disabled = true;

    try {
      const result = await apiPost("companions/remove/", {
        companion,
      });

      alert(result.message || "Companion removed.");

      await loadDashboard();
    } catch (error) {
      alert(error.message);
    } finally {
      button.disabled = !dashboardIsAuthenticated();
    }
  }
});

// ==========================================
// ADD COMPANION BUTTON
// ==========================================

addCompanionBtn?.addEventListener("click", () => {
  openAddCompanionModal();
});

// ==========================================
// ACTIVE COMPANION CUSTOMIZATION
// ==========================================

document.getElementById("activeCustomizeBtn")?.addEventListener("click", () => {
  const active =
    currentUser?.activeCompanion || currentUser?.selectedCompanions?.[0];

  if (active) {
    openCustomizeModal(active);
  }
});

// ==========================================
// CLOSE MODALS
// ==========================================

document.querySelectorAll("[data-close]").forEach((button) => {
  button.addEventListener("click", () => {
    closeModal(document.getElementById(button.dataset.close));
  });
});

[addCompanionModal, customizeCompanionModal].forEach((modal) => {
  modal?.addEventListener("click", (event) => {
    if (event.target === modal) {
      closeModal(modal);
    }
  });
});

// ==========================================
// UPGRADE BUTTONS
// ==========================================

function goToUpgradePage() {
  window.location.href = "../UPGRADE/index.html";
}

document
  .getElementById("upgradeBtn")
  ?.addEventListener("click", goToUpgradePage);

document
  .getElementById("companionUpgradeBtn")
  ?.addEventListener("click", goToUpgradePage);

// ==========================================
// NOTIFICATIONS
// ==========================================

document.querySelector(".notification-btn")?.addEventListener("click", () => {
  alert("You have no new notifications.");
});

// ==========================================
// LOAD DASHBOARD
// ==========================================

function loadDashboard() {
  if (dashboardSessionInvalidated) {
    return Promise.resolve(false);
  }

  if (dashboardPendingRequest) {
    return dashboardPendingRequest;
  }

  const version = getDashboardAuthVersion();

  const request = performDashboardLoad(version);

  dashboardPendingRequest = request;

  const release = () => {
    if (dashboardPendingRequest === request) {
      dashboardPendingRequest = null;
    }
  };

  request.then(release, release);

  return request;
}

async function performDashboardLoad(version) {
  dashboardLoading = true;

  try {
    const response = await fetch(`${API_URL}me/`, {
      method: "GET",
      credentials: "include",
      cache: "no-store",
    });

    if (version !== getDashboardAuthVersion()) {
      return false;
    }

    if (response.status === 401) {
      clearDashboardSubscription();

      alert("Your login session has expired. Please log in again.");

      return false;
    }

    if (!response.ok) {
      throw new Error("Could not retrieve your account.");
    }

    const result = await response.json();

    if (version !== getDashboardAuthVersion()) {
      return false;
    }

    const user = initializeDashboardSubscription(result);

    const fullName =
      `${user.firstName || ""} ${user.lastName || ""}`.trim();

    if (userName) {
      userName.textContent = fullName || "there";
    }

    updatePlanUI(user);
    updateMessageUsage(user);
    updateCompanionInterface(user);
    updateDashboardControls();

    window.dispatchEvent(
      new CustomEvent("buddies:dashboard-loaded", {
        detail: getDashboardSubscriptionState()
      })
    );

    scheduleDashboardExpiryCheck();

    console.log("BUDDIES DASHBOARD LOADED");

    return true;

  } catch (error) {
    if (version !== getDashboardAuthVersion()) {
      return false;
    }

    clearDashboardSubscription();

    console.error("DASHBOARD ERROR:", error);

    alert(
      "Could not load your dashboard. Please check your connection and try again."
    );

    return false;

  } finally {
    dashboardLoading = false;
  }
}

// ==========================================
// INITIALISE DASHBOARD
// ==========================================

window.addEventListener("buddies:subscription-changed", () => {
  if (!dashboardIsAuthenticated()) {
    clearDashboardIntelligence();
    updateDashboardControls();
    return;
  }

  updatePlanUI(currentUser);
  updateMessageUsage(currentUser);
  updateCompanionInterface(currentUser);
  updateDashboardControls();
});

document.getElementById("startChatBtn")
  ?.closest("a")
  ?.addEventListener("click", (event) => {
    if (
      !dashboardIsAuthenticated() ||
      !getDashboardFeatureAccess().canAccessCompanion(
        currentUser.activeCompanion
      )
    ) {
      event.preventDefault();
    }
  });

window.addEventListener("focus", () => {
  if (dashboardIsAuthenticated()) {
    loadDashboard();
  }
});

document.addEventListener("visibilitychange", () => {
  if (
    document.visibilityState === "visible" &&
    dashboardIsAuthenticated()
  ) {
    loadDashboard();
  }
});

updateDashboardControls();

loadDashboard();

