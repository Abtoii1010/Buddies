// ==========================================
// GET SELECTED COMPANION
// ==========================================

const companions = JSON.parse(
  sessionStorage.getItem("selectedCompanions") || "[]",
);

const characterType = companions[0] || "Your Companion";

document.getElementById("characterType").textContent = characterType;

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
// DISPLAY CHARACTER IMAGE
// ==========================================

const characterImage = document.getElementById("characterImage");

if (companionImages[characterType]) {
  characterImage.src = "../SIGN  UP 3/Img/" + companionImages[characterType];

  characterImage.style.display = "block";

  characterImage.onerror = function () {
    console.log("Image failed to load:", characterImage.src);
  };

  characterImage.onload = function () {
    console.log("Character image loaded successfully!");
  };
} else {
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

  // VALIDATION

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

  // SAVE PREFERENCES IN SESSION STORAGE

  sessionStorage.setItem("companionCustomName", companionName);

  sessionStorage.setItem("companionPersonality", JSON.stringify(personality));

  sessionStorage.setItem("communicationStyle", communication.value);

  sessionStorage.setItem("customInstructions", instructions);

  // COLLECT ALL USER INFORMATION

  let selectedCompanions = [];

  try {
    selectedCompanions = JSON.parse(
      sessionStorage.getItem("selectedCompanions") || "[]",
    );
  } catch (error) {
    selectedCompanions = [];
  }

  const profileData = {
    firstName: sessionStorage.getItem("firstName") || "",

    lastName: sessionStorage.getItem("lastName") || "",

    dateOfBirth: sessionStorage.getItem("dateOfBirth") || "",

    gender: sessionStorage.getItem("gender") || "",

    selectedCompanions: selectedCompanions,

    companionCustomName: companionName,

    companionPersonality: personality,

    communicationStyle: communication.value,

    customInstructions: instructions,
  };

  // SEND PROFILE TO DJANGO

  try {
    continueBtn.disabled = true;

    continueBtn.textContent = "Saving...";

    // GET CSRF TOKEN

    const csrfResponse = await fetch(
      "http://127.0.0.1:8000/api/accounts/csrf/",
      {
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
      throw new Error(
        "Security token missing. Please refresh the page and try again.",
      );
    }

    // POST PROFILE DATA

    const response = await fetch(
      "http://127.0.0.1:8000/api/accounts/save-profile/",
      {
        method: "POST",

        credentials: "include",

        headers: {
          "Content-Type": "application/json",

          "X-CSRFToken": csrfToken,
        },

        body: JSON.stringify(profileData),
      },
    );

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "Your profile could not be saved.");
    }

    // SUCCESS
    console.log("Profile saved successfully:", result);

    console.log("ABOUT TO OPEN DASHBOARD");

    window.location.replace("http://127.0.0.1:5500/DASHBOARD/index.html");
  } catch (error) {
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

  window.location.href = "../SIGN UP 4/index.html";
});
