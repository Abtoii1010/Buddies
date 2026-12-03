// ==========================================
// BUDDIES DASHBOARD
// ==========================================

const API_URL = "http://127.0.0.1:8000/api/accounts";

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
// LOAD DASHBOARD
// ==========================================

async function loadDashboard() {
  try {
    const response = await fetch(`${API_URL}/me/`, {
      method: "GET",
      credentials: "include",
    });

    if (response.status === 401) {
      alert(
        "Dashboard received 401: Django does not recognise your login session.",
      );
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

    userName.textContent = fullName || "there";

    // ======================================
    // GET COMPANION INFORMATION
    // ======================================

    const companionType = user.selectedCompanions?.[0] || "Your Companion";

    const companionName = user.companionName || "Your Companion";

    const personality = user.companionPersonality || [];

    const communicationStyle = user.communicationStyle || "";

    const customInstructions = user.customInstructions || "";

    // ======================================
    // DISPLAY COMPANION DETAILS
    // ======================================

    companionNameElement.textContent = companionName;

    companionTypeElement.textContent = companionType;

    personalityElement.textContent =
      personality.length > 0
        ? "Personality: " + personality.join(", ")
        : "Your companion is ready to connect with you.";

    // ======================================
    // DISPLAY COMPANION IMAGE
    // ======================================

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

    // ======================================
    // SAVE COMPANION DATA FOR OTHER PAGES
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
// UPGRADE BUTTON
// ==========================================

document.getElementById("upgradeBtn")?.addEventListener("click", () => {
  alert("More Buddies plans are coming soon!");
});

// ==========================================
// START CHAT BUTTON
// ==========================================

document.getElementById("startChatBtn")?.addEventListener("click", (event) => {
  event.preventDefault();
  alert("Your chat experience is coming soon!");
});

// ==========================================
// NOTIFICATIONS
// ==========================================

document.querySelector(".notification-btn")?.addEventListener("click", () => {
  alert("You have no new notifications.");
});

// ==========================================
// NEW CHAT BUTTON
// ==========================================

document.getElementById("newChatBtn")?.addEventListener("click", () => {
  window.location.href = "../CHAT/index.html";
});

// ==========================================
// LOAD
// ==========================================

loadDashboard();
