// ==========================================
// BUDDIES DASHBOARD
// COMPANION MANAGEMENT CENTRE
// ==========================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts/";

let currentUser = null;
let companionModalMode = "add";
let companionBeingReplaced = null;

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
// ==========================================
// CSRF TOKEN
// ==========================================

let csrfToken = null;

async function ensureCSRFToken() {
  try {
    const response = await fetch(`${API_URL}csrf/`, {
      method: "GET",
      credentials: "include",
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(`CSRF request failed: ${response.status}`);
    }

    const result = await response.json();

    if (!result.success || !result.csrfToken) {
      throw new Error("Server did not provide a CSRF token.");
    }

    csrfToken = result.csrfToken;

    console.log("CSRF TOKEN OBTAINED SUCCESSFULLY");

    return csrfToken;
  } catch (error) {
    console.error("CSRF TOKEN ERROR:", error);

    throw new Error("Could not obtain security token. Please refresh.");
  }
}
// ==========================================
// API REQUESTS
// ==========================================

async function apiPost(endpoint, payload) {
  const csrfToken = await ensureCSRFToken();

  const response = await fetch(`${API_URL}${endpoint}`, {
    method: "POST",

    credentials: "include",

    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },

    body: JSON.stringify(payload),
  });

  let result;

  try {
    result = await response.json();
  } catch {
    throw new Error("The server returned an invalid response.");
  }

  if (!response.ok || !result.success) {
    throw new Error(result.message || "The request could not be completed.");
  }

  return result;
}

// ==========================================
// PLAN DISPLAY
// ==========================================

function updatePlanUI(user) {
  const planNames = {
    free: "FREE PLAN",
    standard: "STANDARD PLAN",
    premium: "PREMIUM PLAN",
  };

  const plan = user.plan || "free";

  const planName = planNames[plan] || "FREE PLAN";

  document.querySelectorAll(".plan-badge").forEach((badge) => {
    badge.textContent = planName;
  });

  const sidebarPlan =
    document.getElementById("sidebarPlan") ||
    document.querySelector(".sidebar-bottom p");

  if (sidebarPlan) {
    sidebarPlan.textContent = planName;
  }

  sessionStorage.setItem("buddiesPlan", plan);
}

// ==========================================
// DAILY MESSAGE USAGE
// ==========================================

function updateMessageUsage(user) {
  const usageContainer = document.getElementById("usageContainer");

  const usageText = document.getElementById("messageUsage");

  const usageBar = document.getElementById("usageBar");

  if (!usageContainer || !usageText || !usageBar) {
    console.error("Message usage HTML elements not found.");
    return;
  }

  const hasUsageData =
    Object.prototype.hasOwnProperty.call(user, "messagesUsed") &&
    Object.prototype.hasOwnProperty.call(user, "dailyMessageLimit") &&
    Object.prototype.hasOwnProperty.call(user, "messagesRemaining");

  if (!hasUsageData) {
    usageText.textContent = "Unable to load message allowance.";
    usageBar.style.width = "0%";
    return;
  }

  const messagesUsed = Number(user.messagesUsed);

  const dailyLimit = Number(user.dailyMessageLimit);

  const messagesRemaining = Number(user.messagesRemaining);

  if (
    !Number.isFinite(messagesUsed) ||
    !Number.isFinite(dailyLimit) ||
    !Number.isFinite(messagesRemaining) ||
    messagesUsed < 0 ||
    dailyLimit < 0 ||
    messagesRemaining < 0
  ) {
    usageText.textContent = "Invalid message allowance.";
    usageBar.style.width = "0%";
    return;
  }

  usageText.textContent = `${messagesRemaining} of ${dailyLimit} messages remaining today`;

  const percentage =
    dailyLimit > 0 ? Math.min(100, (messagesUsed / dailyLimit) * 100) : 0;

  usageBar.style.width = `${percentage}%`;

  usageContainer.style.display = "block";

  sessionStorage.setItem("messagesRemaining", String(messagesRemaining));

  sessionStorage.setItem("dailyMessageLimit", String(dailyLimit));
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

function getPersonalityText(user, companion) {
  const settings = getCompanionSettings(user, companion);

  const personality = Array.isArray(settings.personality)
    ? settings.personality
    : [];

  return personality.length
    ? personality.join(", ")
    : "Personality not customized yet.";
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

function renderActiveCompanion(user) {
  const selected = user.selectedCompanions || [];

  const active = user.activeCompanion || selected[0] || null;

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
    }

    return;
  }

  const settings = getCompanionSettings(user, active);

  const name = settings.name || active;

  if (companionNameElement) {
    companionNameElement.textContent = name;
  }

  if (companionTypeElement) {
    companionTypeElement.textContent = active;
  }

  if (personalityElement) {
    const personality = Array.isArray(settings.personality)
      ? settings.personality
      : [];

    personalityElement.textContent = personality.length
      ? "Personality: " + personality.join(", ")
      : "Your companion is ready to connect with you.";
  }

  if (characterImage) {
    const image = companionImages[active];

    if (image) {
      characterImage.src = IMAGE_PATH + image;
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
  const selected = user.selectedCompanions || [];

  const plan = user.plan || "free";

  const limit = Number(user.companionLimit ?? 1);

  if (companionCount) {
    companionCount.textContent = `${selected.length} / ${limit}`;
  }

  if (replacementCount) {
    if (user.unlimitedReplacements) {
      replacementCount.textContent = "Unlimited";
    } else if (Number(user.replacementLimit || 0) === 0) {
      replacementCount.textContent = "Not included";
    } else {
      replacementCount.textContent = `${user.replacementsRemaining} of ${user.replacementLimit} left`;
    }
  }

  if (companionPlanNotice) {
    companionPlanNotice.style.display = plan === "premium" ? "none" : "flex";

    const noticeTitle = companionPlanNotice.querySelector("h3");

    const noticeText = companionPlanNotice.querySelector("p");

    if (plan === "free") {
      if (noticeTitle) {
        noticeTitle.textContent = "Unlock more companions";
      }

      if (noticeText) {
        noticeText.textContent =
          "Upgrade to Standard to select up to 3 companions and switch between them.";
      }
    }

    if (plan === "standard") {
      if (noticeTitle) {
        noticeTitle.textContent = "Get the full companion experience";
      }

      if (noticeText) {
        noticeText.textContent =
          "Upgrade to Premium for up to 10 companions and unlimited replacements.";
      }
    }
  }

  if (addCompanionBtn) {
    addCompanionBtn.disabled = selected.length >= limit;
  }
}

// ==========================================
// COMPANION CARD RENDERING
// ==========================================

function renderCompanions(user) {
  if (!companionGrid) return;

  const selected = user.selectedCompanions || [];

  const active = user.activeCompanion || selected[0] || "";

  const plan = user.plan || "free";

  const canSwitch = plan !== "free";

  const canReplace =
    user.unlimitedReplacements || Number(user.replacementsRemaining || 0) > 0;

  const canRemove = canReplace && plan !== "free";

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

      const isActive = companion === active;

      const personality = Array.isArray(settings.personality)
        ? settings.personality.join(", ")
        : "";

      return `
      <div class="companion-card ${isActive ? "active" : ""}">

        ${
          isActive
            ? `<span class="card-active-badge">ACTIVE COMPANION</span>`
            : ""
        }

        <div class="card-companion-image">
          ${
            image
              ? `<img src="${IMAGE_PATH}${image}" alt="${escapeHTML(companion)}" onerror="this.style.display='none'">`
              : ""
          }
        </div>

        <h3>${escapeHTML(name)}</h3>

        <p class="card-companion-type">
          ${escapeHTML(companion)}
        </p>

        <p class="card-personality">
          ${
            personality
              ? escapeHTML(personality)
              : "Personality not customized yet."
          }
        </p>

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

          <button
            class="customize-companion-btn"
            data-action="customize"
            data-companion="${escapeHTML(companion)}">
            Customize
          </button>

          ${
            canReplace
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
            canRemove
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

  saveCompanionSession(user);
}

// ==========================================
// MODAL HELPERS
// ==========================================

function openModal(modal) {
  if (modal) {
    modal.classList.add("show");
  }
}

function closeModal(modal) {
  if (modal) {
    modal.classList.remove("show");
  }
}

function closeAllModals() {
  closeModal(addCompanionModal);

  closeModal(customizeCompanionModal);
}

// ==========================================
// ADD COMPANION MODAL
// ==========================================

function openAddCompanionModal() {
  if (!currentUser || !newCompanionSelect) return;

  companionModalMode = "add";

  companionBeingReplaced = null;

  const selected = currentUser.selectedCompanions || [];

  const available = currentUser.availableCompanions || [];

  const unselected = available.filter(
    (companion) => !selected.includes(companion),
  );

  newCompanionSelect.innerHTML = unselected
    .map(
      (companion) => `
    <option value="${escapeHTML(companion)}">
      ${escapeHTML(companion)}
    </option>
  `,
    )
    .join("");

  const heading = addCompanionModal.querySelector("h2");

  const description = addCompanionModal.querySelector(".modal-description");

  if (heading) {
    heading.textContent = "Add a Companion";
  }

  if (description) {
    description.textContent =
      "Choose another companion to add to your account.";
  }

  if (confirmAddCompanion) {
    confirmAddCompanion.textContent = "Add Companion";
  }

  if (unselected.length === 0) {
    alert("You have already selected all available companions.");
    return;
  }

  openModal(addCompanionModal);
}

// ==========================================
// REPLACE COMPANION MODAL
// ==========================================

function openReplaceCompanionModal(oldCompanion) {
  if (!currentUser || !newCompanionSelect) return;

  const selected = currentUser.selectedCompanions || [];

  const available = currentUser.availableCompanions || [];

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

  const heading = addCompanionModal.querySelector("h2");

  const description = addCompanionModal.querySelector(".modal-description");

  if (heading) {
    heading.textContent = "Replace Companion";
  }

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

  confirmAddCompanion.disabled = true;

  try {
    let result;

    if (companionModalMode === "replace") {
      result = await apiPost("companions/replace/", {
        oldCompanion: companionBeingReplaced,
        newCompanion: newCompanion,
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
    confirmAddCompanion.disabled = false;
  }
});

// ==========================================
// CUSTOMIZE COMPANION
// ==========================================

function openCustomizeModal(companion) {
  if (!currentUser) return;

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
    companion: companion,

    name: customCompanionName?.value.trim() || companion,

    personality: personality,

    communicationStyle: customCommunication?.value || "",

    customInstructions: customInstructions?.value.trim() || "",
  };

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
    saveCompanionCustomization.disabled = false;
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

  if (!companion) return;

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
        companion: companion,
      });

      alert(result.message || "Active companion changed.");

      await loadDashboard();
    } catch (error) {
      alert(error.message);
    } finally {
      button.disabled = false;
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
        companion: companion,
      });

      alert(result.message || "Companion removed.");

      await loadDashboard();
    } catch (error) {
      alert(error.message);
    } finally {
      button.disabled = false;
    }
  }
});

// ==========================================
// ADD COMPANION BUTTON
// ==========================================

addCompanionBtn?.addEventListener("click", () => {
  if (!currentUser) return;

  const selected = currentUser.selectedCompanions || [];

  const limit = Number(currentUser.companionLimit || 1);

  if (selected.length >= limit) {
    alert(
      "You have reached your companion limit. Upgrade your plan to add more.",
    );

    return;
  }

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
    const modalId = button.dataset.close;

    closeModal(document.getElementById(modalId));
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
// NEW CHAT
// ==========================================

document.getElementById("newChatBtn")?.addEventListener("click", () => {
  window.location.href = "../CHAT/index.html";
});

// ==========================================
// LOAD DASHBOARD
// ==========================================

async function loadDashboard() {
  try {
    const response = await fetch(`${API_URL}me/`, {
      method: "GET",
      credentials: "include",
    });

    if (response.status === 401) {
      alert("Your login session has expired. Please log in again.");
      return;
    }

    if (!response.ok) {
      throw new Error("Could not retrieve your account.");
    }

    const result = await response.json();

    if (!result.success || !result.user) {
      throw new Error("Unable to identify your account.");
    }

    const user = result.user;

    currentUser = user;

    // USER INFORMATION

    const fullName = `${user.firstName || ""} ${user.lastName || ""}`.trim();

    if (userName) {
      userName.textContent = fullName || "there";
    }

    // PLAN

    updatePlanUI(user);

    // MESSAGE USAGE

    updateMessageUsage(user);

    // COMPANIONS

    updateCompanionInterface(user);

    console.log("BUDDIES DASHBOARD LOADED");

    console.log("USER:", user);
  } catch (error) {
    console.error("DASHBOARD ERROR:", error);

    alert(
      "Could not load your dashboard. Please check your connection and try again.",
    );
  }
}

// ==========================================
// INITIALISE DASHBOARD
// ==========================================

loadDashboard();
