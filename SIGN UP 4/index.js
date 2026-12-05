// ======================================
// BUDDIES - PROFILE REVIEW
// ======================================

// GET SAVED INFORMATION

const email = sessionStorage.getItem("email") || "Not provided";
const firstName = sessionStorage.getItem("firstName") || "";
const lastName = sessionStorage.getItem("lastName") || "";
const dob = sessionStorage.getItem("dateOfBirth") || "";
const gender = sessionStorage.getItem("gender") || "";

// GET SELECTED COMPANIONS

let companions = [];

try {
  companions = JSON.parse(sessionStorage.getItem("selectedCompanions") || "[]");
} catch (error) {
  console.error("Companion loading error:", error);
}

// DISPLAY INFORMATION

document.getElementById("email").textContent = email;
document.getElementById("firstName").textContent = firstName || "Not provided";
document.getElementById("lastName").textContent = lastName || "Not provided";
document.getElementById("gender").textContent = gender || "Not provided";

document.getElementById("dob").textContent = dob
  ? new Date(dob + "T00:00:00").toLocaleDateString("en-GB")
  : "Not provided";

// COMPANION INFORMATION

const companionDescriptions = {
  "Male Friend": "A friendly buddy to chat with.",
  "Female Friend": "A supportive friend who listens.",
  "Mother Figure": "A caring and nurturing companion.",
  "Father Figure": "A supportive and guiding companion.",
  Guardian: "A reassuring and dependable companion.",
  Grandparent: "A patient and thoughtful companion.",
  "Financial Coach": "Learn budgeting and financial literacy.",
  Motivator: "Encouragement for your goals and growth.",
  "AI Assistant": "Your intelligent everyday assistant.",
  "Custom AI": "A companion designed around your preferences.",
};

// COMPANION IMAGES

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

// DISPLAY SELECTED COMPANION

const image = document.getElementById("companionImage");

if (companions.length > 0) {
  const selected = companions[0];

  document.getElementById("companionName").textContent = selected;

  document.getElementById("companionDescription").textContent =
    companionDescriptions[selected] || "";

  if (companionImages[selected]) {
    image.src = "../SIGN  UP 3/Img/" + companionImages[selected];
    image.style.display = "block";
  }
} else {
  image.style.display = "none";
}

// EDIT BUTTONS

document.addEventListener("click", function (event) {
  const editButton = event.target.closest(".edit-btn");

  if (!editButton) return;

  const page = editButton.dataset.page;

  if (page) {
    window.location.href = page;
  }
});

// BACK BUTTON

document.getElementById("backBtn").addEventListener("click", function () {
  window.location.href = "../SIGN  UP 3/index.html";
});

// ======================================
// TERMS AND CONDITIONS
// ======================================

const terms = document.getElementById("terms");
const createBtn = document.getElementById("createBtn");

createBtn.disabled = !terms.checked;

terms.addEventListener("change", function () {
  createBtn.disabled = !terms.checked;
});

// ======================================
// CREATE ACCOUNT AND CONTINUE
// ======================================

createBtn.addEventListener("click", async function (event) {
  event.preventDefault();

  if (!terms.checked) {
    alert("Please agree to the Terms of Service and Privacy Policy.");
    return;
  }

  createBtn.disabled = true;
  createBtn.textContent = "Saving Your Profile...";

  try {
    // GET CSRF TOKEN

    const csrfResponse = await fetch(
      "http://127.0.0.1:8000/api/accounts/csrf/",
      {
        method: "GET",
        credentials: "include",
      },
    );

    if (!csrfResponse.ok) {
      throw new Error("Could not connect to Django.");
    }

    // READ CSRF COOKIE

    const csrfToken = document.cookie
      .split("; ")
      .find((row) => row.startsWith("csrftoken="))
      ?.split("=")[1];

    if (!csrfToken) {
      throw new Error("Security token not found. Refresh and try again.");
    }

    // SEND PROFILE TO DJANGO

    const response = await fetch(
      "http://127.0.0.1:8000/api/accounts/save-profile/",
      {
        method: "POST",
        credentials: "include",

        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": decodeURIComponent(csrfToken),
        },

        body: JSON.stringify({
          firstName: firstName,
          lastName: lastName,
          dateOfBirth: dob,
          gender: gender,
          selectedCompanions: companions,
        }),
      },
    );

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "Your profile could not be saved.");
    }

    // PROFILE SAVED SUCCESSFULLY

    console.log("Profile saved successfully:", result);

    console.log("Opening companion personalisation...");

    // MOVE TO SIGNUP 5

    window.location.assign("http://127.0.0.1:5500/SIGNUP%205/index.html");
  } catch (error) {
    console.error("Profile saving error:", error);

    alert(error.message);

    createBtn.disabled = false;
    createBtn.textContent = "Create My Account →";
  }
});

// ======================================
// PAGE LOADED
// ======================================

console.log("Buddies profile review loaded successfully.");
