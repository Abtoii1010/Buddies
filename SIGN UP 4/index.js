// ==========================================
// BUDDIES - FINAL SIGNUP REVIEW
// ==========================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts";

const PERSONALISATION_URL = "../SIGNUP%205/index.html";
git;

// ==========================================
// GET SAVED INFORMATION
// ==========================================

const email = (sessionStorage.getItem("email") || "").trim().toLowerCase();
const firstName = sessionStorage.getItem("firstName") || "";
const lastName = sessionStorage.getItem("lastName") || "";
const dob = sessionStorage.getItem("dateOfBirth") || "";
const gender = sessionStorage.getItem("gender") || "";
const password = sessionStorage.getItem("password") || "";

let selectedCompanions = [];

try {
  selectedCompanions = JSON.parse(
    sessionStorage.getItem("selectedCompanions") || "[]",
  );
} catch (error) {
  console.error("Could not load companion:", error);
}

// ==========================================
// DISPLAY ACCOUNT INFORMATION
// ==========================================

document.getElementById("email").textContent = email || "Not provided";
document.getElementById("firstName").textContent = firstName || "Not provided";
document.getElementById("lastName").textContent = lastName || "Not provided";
document.getElementById("dob").textContent = dob || "Not provided";
document.getElementById("gender").textContent = gender || "Not provided";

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

const selectedCompanion = selectedCompanions[0];

if (selectedCompanion && companionDetails[selectedCompanion]) {
  const details = companionDetails[selectedCompanion];

  companionName.textContent = selectedCompanion;
  companionDescription.textContent = details.description;
  companionImage.src = details.image;
} else {
  companionName.textContent = "Not selected";
  companionDescription.textContent = "Your chosen companion will appear here.";
}

// ==========================================
// TERMS CHECKBOX
// ==========================================

const terms = document.getElementById("terms");
const createBtn = document.getElementById("createBtn");

createBtn.disabled = !terms.checked;

terms.addEventListener("change", () => {
  createBtn.disabled = !terms.checked;
});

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

document.getElementById("backBtn").addEventListener("click", () => {
  window.location.href = "../SIGN%20%20UP%203/index.html";
});

// ==========================================
// SAFE JSON RESPONSE
// ==========================================

async function readResponse(response) {
  const contentType = response.headers.get("content-type") || "";

  if (!contentType.includes("application/json")) {
    const responseText = await response.text();

    console.error("Non-JSON server response:", responseText);

    throw new Error(
      `Server returned an unexpected response (${response.status}).`,
    );
  }

  return response.json();
}

// ==========================================
// GET CSRF TOKEN
// ==========================================

async function getCSRFToken() {
  const response = await fetch(`${API_URL}/csrf/`, {
    credentials: "include",
  });

  const data = await readResponse(response);

  if (!response.ok || !data.csrfToken) {
    throw new Error(data.message || "Could not obtain security token.");
  }

  return data.csrfToken;
}

// ==========================================
// LOGIN EXISTING ACCOUNT
// ==========================================

async function loginExistingAccount(csrfToken) {
  const response = await fetch(`${API_URL}/login/`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },
    body: JSON.stringify({
      email,
      password,
    }),
  });

  const data = await readResponse(response);

  if (!response.ok || !data.success) {
    throw new Error(data.message || "Could not log in to your account.");
  }
}

// ==========================================
// CREATE OR RECOVER ACCOUNT
// ==========================================

async function createOrRecoverAccount(csrfToken) {
  const response = await fetch(`${API_URL}/register/`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },
    body: JSON.stringify({
      email,
      password,
    }),
  });

  const data = await readResponse(response);

  if (response.ok && data.success) {
    return;
  }

  if (response.status === 409) {
    await loginExistingAccount(csrfToken);
    return;
  }

  throw new Error(data.message || "Account creation failed.");
}

// ==========================================
// SAVE BASIC PROFILE
// ==========================================

async function saveBasicProfile(csrfToken) {
  const response = await fetch(`${API_URL}/save-profile/`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },
    body: JSON.stringify({
      firstName,
      lastName,
      dateOfBirth: dob,
      gender,
      selectedCompanions,
    }),
  });

  const data = await readResponse(response);

  if (!response.ok || !data.success) {
    throw new Error(data.message || "Could not save your profile.");
  }
}

// ==========================================
// CREATE ACCOUNT BUTTON
// ==========================================

createBtn.addEventListener("click", async () => {
  if (!terms.checked) {
    alert("Please agree to the Terms of Service.");
    return;
  }

  if (
    !email ||
    !password ||
    !firstName ||
    !lastName ||
    !dob ||
    !gender ||
    !selectedCompanion
  ) {
    alert("Some information is missing. Please review your signup.");
    return;
  }

  createBtn.disabled = true;
  createBtn.textContent = "Creating account...";

  try {
    // GET INITIAL CSRF TOKEN
    const csrfToken = await getCSRFToken();

    // CREATE ACCOUNT OR RECOVER EXISTING ACCOUNT
    await createOrRecoverAccount(csrfToken);

    // GET A FRESH CSRF TOKEN AFTER LOGIN
    const freshCSRFToken = await getCSRFToken();

    createBtn.textContent = "Saving your profile...";

    // SAVE BASIC PROFILE
    await saveBasicProfile(freshCSRFToken);
    createBtn.textContent = "Opening personalisation...";

    window.location.assign(PERSONALISATION_URL);
  } catch (error) {
    console.error("SIGNUP ERROR:", error);

    alert(error.message);

    createBtn.disabled = false;
    createBtn.textContent = "Create Account";
  }
});
