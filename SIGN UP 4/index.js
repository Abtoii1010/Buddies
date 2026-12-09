// ==========================================
// BUDDIES - SIGNUP 4
// FINAL ACCOUNT REVIEW
// ==========================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts";

const PERSONALISATION_URL = "../SIGNUP%205/index.html";

// ==========================================
// STORAGE HELPERS
// ==========================================

function getSavedValue(key) {
  return (
    sessionStorage.getItem(key) ||
    localStorage.getItem(key) ||
    ""
  ).trim();
}

function getSavedCompanions() {
  try {
    const saved =
      sessionStorage.getItem("selectedCompanions") ||
      localStorage.getItem("selectedCompanions") ||
      "[]";

    const parsed = JSON.parse(saved);

    if (!Array.isArray(parsed)) {
      return [];
    }

    return parsed.filter((item) => typeof item === "string" && item.trim());
  } catch (error) {
    console.error("COMPANION STORAGE ERROR:", error);
    return [];
  }
}

// ==========================================
// LOAD USER INFORMATION
// ==========================================

const email = getSavedValue("email").toLowerCase();

const firstName = getSavedValue("firstName");

const lastName = getSavedValue("lastName");

const dob = getSavedValue("dateOfBirth");

const gender = getSavedValue("gender");

const selectedCompanions = getSavedCompanions();

const selectedCompanion = selectedCompanions[0] || "";

// ==========================================
// DISPLAY INFORMATION
// ==========================================

function displayValue(id, value) {
  const element = document.getElementById(id);

  if (element) {
    element.textContent = value || "Not provided";
  }
}

displayValue("email", email);
displayValue("firstName", firstName);
displayValue("lastName", lastName);
displayValue("dob", dob);
displayValue("gender", gender);

// ==========================================
// COMPANION INFORMATION
// ==========================================

const companionName = document.getElementById("companionName");

const companionDescription = document.getElementById("companionDescription");

const companionImage = document.getElementById("companionImage");

const companionDetails = {
  "Male Friend": {
    description: "A friendly buddy to chat with.",
    image: "../SIGN%20%20UP%203/Img/male-friend.jpg",
  },

  "Female Friend": {
    description: "A supportive friend who listens.",
    image: "../SIGN%20%20UP%203/Img/female-friend.jpg",
  },

  "Mother Figure": {
    description: "A caring and nurturing companion.",
    image: "../SIGN%20%20UP%203/Img/mother.jpg",
  },

  "Father Figure": {
    description: "A supportive and guiding companion.",
    image: "../SIGN%20%20UP%203/Img/father.jpg",
  },

  Guardian: {
    description: "A reassuring and dependable companion.",
    image: "../SIGN%20%20UP%203/Img/guardian.png",
  },

  Grandparent: {
    description: "A patient and thoughtful companion.",
    image: "../SIGN%20%20UP%203/Img/grandparent.jpg",
  },

  "Financial Coach": {
    description: "Learn budgeting and financial literacy.",
    image: "../SIGN%20%20UP%203/Img/financial.jpg",
  },

  Motivator: {
    description: "Encouragement for your goals and growth.",
    image: "../SIGN%20%20UP%203/Img/motivator.jpg",
  },

  "AI Assistant": {
    description: "Your intelligent everyday assistant.",
    image: "../SIGN%20%20UP%203/Img/ai-robot.png",
  },

  "Custom AI": {
    description: "Create a companion that suits you.",
    image: "../SIGN%20%20UP%203/Img/custom-ai.png",
  },
};

if (selectedCompanion && companionDetails[selectedCompanion]) {
  const details = companionDetails[selectedCompanion];

  if (companionName) {
    companionName.textContent = selectedCompanion;
  }

  if (companionDescription) {
    companionDescription.textContent = details.description;
  }

  if (companionImage) {
    companionImage.src = details.image;
    companionImage.alt = selectedCompanion;
  }
} else {
  if (companionName) {
    companionName.textContent = "Not selected";
  }

  if (companionDescription) {
    companionDescription.textContent =
      "Your chosen companion will appear here.";
  }
}

// ==========================================
// TERMS AND CONDITIONS
// ==========================================

const terms = document.getElementById("terms");

const createBtn = document.getElementById("createBtn");

if (!terms || !createBtn) {
  console.error("Signup 4: Required HTML elements are missing.");
} else {
  createBtn.disabled = !terms.checked;

  terms.addEventListener("change", () => {
    createBtn.disabled = !terms.checked;
  });
}

// ==========================================
// EDIT BUTTONS
// ==========================================

document.querySelectorAll(".edit-btn").forEach((button) => {
  button.addEventListener("click", () => {
    const page = button.dataset.page;

    if (page) {
      window.location.href = page;
    }
  });
});

// ==========================================
// BACK BUTTON
// ==========================================

const backBtn = document.getElementById("backBtn");

if (backBtn) {
  backBtn.addEventListener("click", () => {
    window.location.href = "../SIGN%20%20UP%203/index.html";
  });
}

// ==========================================
// VALIDATE SIGNUP INFORMATION
// PASSWORD IS NOT REQUIRED HERE
// ==========================================

function validateSignup() {
  const missingFields = [];

  if (!email) missingFields.push("Email");

  if (!firstName) missingFields.push("First name");

  if (!lastName) missingFields.push("Last name");

  if (!dob) missingFields.push("Date of birth");

  if (!gender) missingFields.push("Gender");

  if (!selectedCompanion) {
    missingFields.push("Companion selection");
  }

  if (missingFields.length > 0) {
    console.error("MISSING SIGNUP INFORMATION:", missingFields);

    alert(
      "Some signup information is missing:\n\n" +
        missingFields.join("\n") +
        "\n\nPlease go back and complete these fields.",
    );

    return false;
  }

  return true;
}

// ==========================================
// RESPONSE HANDLER
// ==========================================

async function readResponse(response) {
  const contentType = response.headers.get("content-type") || "";

  if (!contentType.includes("application/json")) {
    const message = await response.text();

    console.error("SERVER RESPONSE:", message);

    throw new Error(`Unexpected server response (${response.status}).`);
  }

  return await response.json();
}

// ==========================================
// GET CSRF TOKEN
// ==========================================

async function getCSRFToken() {
  const response = await fetch(`${API_URL}/csrf/`, {
    method: "GET",

    credentials: "include",
  });

  const data = await readResponse(response);

  if (!response.ok || !data.csrfToken) {
    throw new Error(data.message || "Unable to connect securely to Buddies.");
  }

  return data.csrfToken;
}

// ==========================================
// SAVE USER PROFILE
// ==========================================

async function saveProfile(csrfToken) {
  const response = await fetch(`${API_URL}/save-profile/`, {
    method: "POST",

    credentials: "include",

    headers: {
      "Content-Type": "application/json",

      "X-CSRFToken": csrfToken,
    },

    body: JSON.stringify({
      firstName: firstName,

      lastName: lastName,

      dateOfBirth: dob,

      gender: gender,

      selectedCompanions: selectedCompanions,
    }),
  });

  const data = await readResponse(response);

  if (!response.ok || !data.success) {
    if (response.status === 401) {
      throw new Error(
        "Your login session has expired. Please return to the first signup form and sign in again.",
      );
    }

    throw new Error(data.message || "Unable to save your profile.");
  }

  return data;
}

// ==========================================
// MAIN SIGNUP PROCESS
// ==========================================

async function completeSignup() {
  if (!terms || !terms.checked) {
    alert("Please agree to the Terms of Service.");

    return;
  }

  if (!validateSignup()) {
    return;
  }

  createBtn.disabled = true;

  createBtn.textContent = "Saving your profile...";

  try {
    // STEP 1: GET CSRF TOKEN

    const csrfToken = await getCSRFToken();

    // STEP 2: SAVE PROFILE TO EXISTING ACCOUNT

    await saveProfile(csrfToken);

    // STEP 3: MOVE TO PERSONALISATION

    createBtn.textContent = "Opening personalisation...";

    window.location.href = PERSONALISATION_URL;
  } catch (error) {
    console.error("BUDDIES SIGNUP ERROR:", error);

    alert(error.message);

    createBtn.disabled = false;

    createBtn.textContent = "Create Account";
  }
}

// ==========================================
// BUTTON EVENT
// ==========================================

if (createBtn) {
  createBtn.addEventListener("click", completeSignup);
}

// ==========================================
// DEBUG INFORMATION
// ==========================================

console.log("BUDDIES SIGNUP 4 LOADED");

console.log({
  email: !!email,

  firstName: !!firstName,

  lastName: !!lastName,

  dob: !!dob,

  gender: !!gender,

  selectedCompanions: selectedCompanions,
});
