// ```javascript
// ==========================================
// BUDDIES DASHBOARD
// ==========================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts/";

// ==========================================
// HTML ELEMENTS
// ==========================================

const userName = document.getElementById("userName");
const companionNameElement = document.getElementById("companionName");
const companionTypeElement = document.getElementById("companionType");
const personalityElement = document.getElementById("personality");
const characterImage = document.getElementById("companionImage");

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

  const sidebarPlan = document.querySelector(".sidebar-bottom p");

  if (sidebarPlan) {
    sidebarPlan.textContent = planName;
  }
}

// ==========================================
// UPDATE DAILY MESSAGE USAGE
// ==========================================

function updateMessageUsage(user) {
  const usageContainer = document.getElementById("usageContainer");

  const usageText = document.getElementById("messageUsage");

  const usageBar = document.getElementById("usageBar");

  if (!usageContainer || !usageText || !usageBar) {
    console.error("Message usage HTML elements not found.");
    return;
  }

  // Require actual backend usage data.
  const hasUsageData =
    Object.prototype.hasOwnProperty.call(user, "messagesUsed") &&
    Object.prototype.hasOwnProperty.call(user, "dailyMessageLimit") &&
    Object.prototype.hasOwnProperty.call(user, "messagesRemaining");

  if (!hasUsageData) {
    usageContainer.style.display = "block";

    usageText.textContent = "Unable to load message allowance.";

    usageBar.style.width = "0%";

    console.error("Django did not return message usage information.", user);

    return;
  }

  const messagesUsed = Number(user.messagesUsed);

  const dailyLimit = Number(user.dailyMessageLimit);

  const messagesRemaining = Number(user.messagesRemaining);

  if (
    !Number.isFinite(messagesUsed) ||
    !Number.isFinite(dailyLimit) ||
    !Number.isFinite(messagesRemaining) ||
    dailyLimit < 0 ||
    messagesUsed < 0 ||
    messagesRemaining < 0
  ) {
    usageText.textContent = "Invalid message allowance.";

    console.error("Invalid usage values:", user);

    return;
  }

  usageText.textContent = `${messagesRemaining} of ${dailyLimit} messages remaining today`;

  const percentage =
    dailyLimit > 0 ? Math.min(100, (messagesUsed / dailyLimit) * 100) : 0;

  usageBar.style.width = `${percentage}%`;

  usageContainer.style.display = "block";

  // Display information only.
  // Django remains the source of truth.

  sessionStorage.setItem("buddiesPlan", user.plan || "free");

  sessionStorage.setItem("messagesRemaining", String(messagesRemaining));

  sessionStorage.setItem("dailyMessageLimit", String(dailyLimit));

  console.log("DAILY MESSAGE USAGE:", {
    plan: user.plan,
    messagesUsed,
    dailyLimit,
    messagesRemaining,
  });
}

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

    // ======================================
    // DISPLAY USER INFORMATION
    // ======================================

    const fullName = `${user.firstName || ""} ${user.lastName || ""}`.trim();

    if (userName) {
      userName.textContent = fullName || "there";
    }

    // ======================================
    // DISPLAY PLAN
    // ======================================

    updatePlanUI(user);

    // ======================================
    // DISPLAY MESSAGE USAGE
    // ======================================

    updateMessageUsage(user);

    // ======================================
    // COMPANION INFORMATION
    // ======================================

    const companionType = user.selectedCompanions?.[0] || "Your Companion";

    const companionName = user.companionName || "Your Companion";

    const personality = user.companionPersonality || [];

    const communicationStyle = user.communicationStyle || "";

    const customInstructions = user.customInstructions || "";

    // ======================================
    // DISPLAY COMPANION DETAILS
    // ======================================

    if (companionNameElement) {
      companionNameElement.textContent = companionName;
    }

    if (companionTypeElement) {
      companionTypeElement.textContent = companionType;
    }

    if (personalityElement) {
      personalityElement.textContent =
        personality.length > 0
          ? "Personality: " + personality.join(", ")
          : "Your companion is ready to connect with you.";
    }

    // ======================================
    // DISPLAY COMPANION IMAGE
    // ======================================

    if (characterImage) {
      if (companionImages[companionType]) {
        characterImage.src =
          "../SIGN  UP 3/Img/" + companionImages[companionType];

        characterImage.style.display = "block";

        characterImage.onerror = function () {
          console.error("Companion image could not be loaded.");

          characterImage.style.display = "none";
        };
      } else {
        characterImage.style.display = "none";
      }
    }

    // ======================================
    // SAVE COMPANION DATA
    // ======================================

    sessionStorage.setItem(
      "selectedCompanions",
      JSON.stringify(user.selectedCompanions || []),
    );

    sessionStorage.setItem("companionCustomName", companionName);

    sessionStorage.setItem("companionPersonality", JSON.stringify(personality));

    sessionStorage.setItem("communicationStyle", communicationStyle);

    sessionStorage.setItem("customInstructions", customInstructions);

    sessionStorage.setItem("email", user.email || "");

    console.log("Dashboard loaded successfully!");

    console.log("User:", user);
  } catch (error) {
    console.error("Dashboard error:", error);

    alert(
      "Could not load your dashboard. Please check your connection and try again.",
    );
  }
}

// ==========================================
// UPGRADE PLAN
// ==========================================

document.getElementById("upgradeBtn")?.addEventListener("click", () => {
  window.location.href = "../UPGRADE/index.html";
});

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
// INITIALISE DASHBOARD
// ==========================================

loadDashboard();
// ```
