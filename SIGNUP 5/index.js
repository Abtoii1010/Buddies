// ==========================================
// BUDDIES - COMPANION PERSONALISATION
// ==========================================

// ==========================================
// GET SELECTED COMPANION
// ==========================================

let companions = [];

try {
  companions = JSON.parse(sessionStorage.getItem("selectedCompanions") || "[]");
} catch (error) {
  console.error("Could not load selected companion:", error);
}

const characterType = companions[0] || "Your Companion";

const characterTypeElement = document.getElementById("characterType");

if (characterTypeElement) {
  characterTypeElement.textContent = characterType;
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

const characterImage = document.getElementById("characterImage");

if (characterImage && companionImages[characterType]) {
  characterImage.src = "../SIGN  UP 3/Img/" + companionImages[characterType];

  characterImage.style.display = "block";

  characterImage.onerror = function () {
    console.error("Character image failed to load:", characterImage.src);
  };
} else if (characterImage) {
  characterImage.style.display = "none";
}

// ==========================================
// GET FORM ELEMENTS
// ==========================================

const nameInput = document.getElementById("companionName");

const instructionInput = document.getElementById("customInstructions");

const count = document.getElementById("count");

const continueBtn = document.getElementById("continueBtn");

const backBtn = document.getElementById("backBtn");

// CHECK REQUIRED HTML ELEMENTS

if (!nameInput || !instructionInput || !count || !continueBtn || !backBtn) {
  console.error("Some required HTML elements are missing.");
}

// ==========================================
// RESTORE SAVED INFORMATION
// ==========================================

nameInput.value = sessionStorage.getItem("companionCustomName") || "";

instructionInput.value = sessionStorage.getItem("customInstructions") || "";

// ==========================================
// RESTORE PERSONALITY
// ==========================================

let savedPersonality = [];

try {
  savedPersonality = JSON.parse(
    sessionStorage.getItem("companionPersonality") || "[]",
  );
} catch (error) {
  savedPersonality = [];
}

document.querySelectorAll('input[name="personality"]').forEach((input) => {
  input.checked = savedPersonality.includes(input.value);
});

// ==========================================
// RESTORE COMMUNICATION STYLE
// ==========================================

const savedCommunication = sessionStorage.getItem("communicationStyle");

if (savedCommunication) {
  const communicationInput = document.querySelector(
    `input[name="communication"][value="${savedCommunication}"]`,
  );

  if (communicationInput) {
    communicationInput.checked = true;
  }
}

// ==========================================
// CHARACTER COUNTER
// ==========================================

function updateCount() {
  count.textContent = instructionInput.value.length;
}

instructionInput.addEventListener("input", updateCount);

updateCount();

// ==========================================
// SAVE AND CONTINUE
// ==========================================

continueBtn.addEventListener("click", async function (event) {
  event.preventDefault();

  const companionName = nameInput.value.trim();

  const personality = Array.from(
    document.querySelectorAll('input[name="personality"]:checked'),
  ).map((input) => input.value);

  const communication = document.querySelector(
    'input[name="communication"]:checked',
  );

  const instructions = instructionInput.value.trim();

  // ========================================
  // VALIDATION
  // ========================================

  if (!companionName) {
    alert("Please give your companion a name.");
    nameInput.focus();
    return;
  }

  if (personality.length === 0) {
    alert("Please select at least one personality.");
    return;
  }

  if (!communication) {
    alert("Please choose a communication style.");
    return;
  }

  // ========================================
  // SAVE TO SESSION STORAGE
  // ========================================

  sessionStorage.setItem("companionCustomName", companionName);

  sessionStorage.setItem("companionPersonality", JSON.stringify(personality));

  sessionStorage.setItem("communicationStyle", communication.value);

  sessionStorage.setItem("customInstructions", instructions);

  // ========================================
  // COLLECT PROFILE INFORMATION
  // ========================================

  const profileData = {
    firstName: sessionStorage.getItem("firstName") || "",
    lastName: sessionStorage.getItem("lastName") || "",
    dateOfBirth: sessionStorage.getItem("dateOfBirth") || "",
    gender: sessionStorage.getItem("gender") || "",

    selectedCompanions: companions,

    companionCustomName: companionName,
    companionPersonality: personality,
    communicationStyle: communication.value,
    customInstructions: instructions,
  };

  // ========================================
  // SAVE PROFILE TO DJANGO
  // ========================================

  try {
    continueBtn.disabled = true;
    continueBtn.textContent = "Saving Your Profile...";

    // GET CSRF TOKEN

    const csrfResponse = await fetch(
      "https://buddies-6c8q.onrender.com/api/accounts/csrf/",
      {
        method: "GET",
        credentials: "include",
      },
    );

    if (!csrfResponse.ok) {
      throw new Error("Could not connect to the Django server.");
    }

    // READ CSRF COOKIE

    const csrfToken = document.cookie
      .split("; ")
      .find((row) => row.startsWith("csrftoken="))
      ?.split("=")[1];

    if (!csrfToken) {
      throw new Error("Security token missing. Please refresh and try again.");
    }

    // SEND PROFILE TO DJANGO

    const response = await fetch(
      "https://buddies-6c8q.onrender.com/api/accounts/save-profile/",
      {
        method: "POST",
        credentials: "include",

        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": decodeURIComponent(csrfToken),
        },

        body: JSON.stringify(profileData),
      },
    );

    // READ SERVER RESPONSE

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "Your profile could not be saved.");
    }

    // ========================================
    // SUCCESS - OPEN DASHBOARD
    // ========================================

    console.log("Profile saved successfully:", result);

    console.log("Opening Buddies dashboard...");

    window.location.assign(
      "https://buddies-theta.vercel.app/DASHBOARD/index.html",
    );
  } catch (error) {
    // ========================================
    // ERROR HANDLING
    // ========================================

    console.error("Profile saving error:", error);

    alert(error.message);

    continueBtn.disabled = false;
    continueBtn.textContent = "Continue";
  }
});

// ==========================================
// BACK BUTTON
// ==========================================

backBtn.addEventListener("click", function (event) {
  event.preventDefault();

  window.location.href = "../SIGN  UP 4/index.html";
});

// ==========================================
// INITIALISATION
// ==========================================

console.log("Buddies personalisation page loaded successfully.");
